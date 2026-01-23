import av
import logging
from typing import Optional
from PyQt6.QtGui import QImage, QPixelFormat
import numpy as np

logger = logging.getLogger("VideoDecoder")

class VideoDecoder:
    def __init__(self):
        self.codec = av.CodecContext.create('h264', 'r')
        self.codec_initialized = False

    def decode(self, packet_data: bytes) -> list[av.VideoFrame]:
        """
        Decodes a raw H.264 packet and returns a list of frames.
        """
        try:
            packets = self.codec.parse(packet_data)
            frames = []
            for packet in packets:
                frames.extend(self.codec.decode(packet))
            return frames
        except Exception as e:
            logger.error(f"Decoding error: {e}")
            return []

    def to_qimage(self, frame: av.VideoFrame) -> Optional[QImage]:
        """
        Converts an av.VideoFrame to QImage.
        """
        try:
            # Convert to RGB24 for Qt
            # Note: This conversion can be CPU intensive.
            # Ideally we use OpenGL to render YUV directly, but for MVP QImage is fine.
            # Using to_ndarray -> QImage is standard.

            # Using 'format=rgb24'
            img_data = frame.to_ndarray(format='rgb24')
            h, w, ch = img_data.shape
            bytes_per_line = ch * w

            # Create QImage from data (copy=False usually unsafe if data goes out of scope,
            # but here we return the QImage which might detach?
            # Better to copy to be safe or ensure reference flows.)
            # Actually, `to_ndarray` returns a new numpy array. QImage checks scope.

            q_img = QImage(img_data.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            return q_img.copy() # Return a copy to own the data
        except Exception as e:
            logger.error(f"Frame conversion error: {e}")
            return None
