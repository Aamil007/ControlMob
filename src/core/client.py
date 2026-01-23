import socket
import struct
import logging
import threading
import time
from PyQt6.QtCore import QObject, QThread, pyqtSignal, Qt
from PyQt6.QtGui import QImage

from .video_decoder import VideoDecoder
from .input_controller import InputController

logger = logging.getLogger("ScrcpyClient")

# Flags from Streamer.java
PACKET_FLAG_CONFIG = 1 << 63
PACKET_FLAG_KEY_FRAME = 1 << 62

class VideoThread(QThread):
    frame_ready = pyqtSignal(QImage, int, int) # Image, Width, Height
    stream_stopped = pyqtSignal()

    def __init__(self, sock: socket.socket):
        super().__init__()
        self.sock = sock
        self.decoder = VideoDecoder()
        self.running = True
        self.width = 0
        self.height = 0
        self.device_name = ""

    def read_exactly(self, size):
        data = b""
        while len(data) < size:
            chunk = self.sock.recv(size - len(data))
            if not chunk:
                raise ConnectionError("Socket closed prematurely")
            data += chunk
        return data

    def run(self):
        try:
            # 1. Read Dummy Byte
            dummy = self.read_exactly(1)
            if dummy != b'\x00':
                logger.warning(f"Unexpected dummy byte: {dummy}")

            # 2. Read Device Name (64 bytes)
            device_name_bytes = self.read_exactly(64)
            self.device_name = device_name_bytes.decode("utf-8").strip('\x00')
            logger.info(f"Connected to device: {self.device_name}")

            # 3. Read Codec Metadata (4+4+4 = 12 bytes)
            # Codec ID (4), Width (4), Height (4)
            codec_id = struct.unpack(">I", self.read_exactly(4))[0] # Big-endian
            self.width = struct.unpack(">I", self.read_exactly(4))[0]
            self.height = struct.unpack(">I", self.read_exactly(4))[0]

            logger.info(f"Stream Info: CodecID={codec_id}, Res={self.width}x{self.height}")

            # 4. Stream Loop
            while self.running:
                # Read PTS (8 bytes)
                pts_data = self.read_exactly(8)
                pts_flags = struct.unpack(">Q", pts_data)[0]

                is_config = (pts_flags & PACKET_FLAG_CONFIG) != 0
                is_key_frame = (pts_flags & PACKET_FLAG_KEY_FRAME) != 0
                pts = pts_flags & ~(PACKET_FLAG_CONFIG | PACKET_FLAG_KEY_FRAME)

                # Read Packet Size (4 bytes)
                size_data = self.read_exactly(4)
                packet_size = struct.unpack(">I", size_data)[0]

                # Read Packet Data
                packet_data = self.read_exactly(packet_size)

                if is_config:
                    # In Scrcpy 2.1, "If it is a config packet, it contains the codec specific data"
                    # We might need to feed this to the decoder or it might be internal config.
                    # For H.264, this is usually SPS/PPS.
                    # IMPORTANT: If we get a config packet mid-stream, it usually implies a format change (rotation).
                    # But Scrcpy v2 also sends raw packets.
                    # Actually, `ScreenEncoder` writes to `streamer.writePacket`.
                    # And `streamer` sets `PACKET_FLAG_CONFIG` if `MediaCodec.BUFFER_FLAG_CODEC_CONFIG` is set.
                    # PyAV usually handles this if we feed it to the decoder.
                    pass

                # Decode
                # We always feed data to the decoder. It handles SPS/PPS updates internally.
                frames = self.decoder.decode(packet_data)
                for frame in frames:
                    img = self.decoder.to_qimage(frame)
                    if img:
                        self.frame_ready.emit(img, img.width(), img.height())

        except Exception as e:
            logger.error(f"Video loop error: {e}")
        finally:
            self.stream_stopped.emit()
            try:
                self.sock.close()
            except:
                pass

    def stop(self):
        self.running = False
        self.wait()


class ScrcpyClient(QObject):
    def __init__(self, host: str = "127.0.0.1", port: int = 27183):
        super().__init__()
        self.host = host
        self.port = port
        self.video_thread: Optional[VideoThread] = None
        self.control_socket: Optional[socket.socket] = None
        self.controller: Optional[InputController] = None

    def start(self):
        """Connects to the server and starts the video thread."""
        try:
            # Connect to Video Socket
            video_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            video_sock.connect((self.host, self.port))

            self.video_thread = VideoThread(video_sock)
            self.video_thread.start()

            # Connect to Control Socket
            # The server expects sequential connections: Video -> Control -> Audio
            self.control_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.control_socket.connect((self.host, self.port))
            logger.info("Connected to control socket")

            self.controller = InputController(self.control_socket)

        except Exception as e:
            logger.error(f"Failed to connect to scrcpy server: {e}")
            raise e

    def stop(self):
        if self.video_thread:
            self.video_thread.stop()
