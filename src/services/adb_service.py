import os
import time
import subprocess
import logging
from typing import List, Optional
import adbutils
from adbutils import adb

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AdbService")

class AdbService:
    def __init__(self):
        self.server_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../resources/scrcpy-server.jar"))
        if not os.path.exists(self.server_path):
            raise FileNotFoundError(f"Server binary not found at {self.server_path}")

    def get_devices(self) -> List[adbutils.AdbDevice]:
        """Returns a list of connected devices."""
        try:
            return adb.device_list()
        except Exception as e:
            logger.error(f"Error listing devices: {e}")
            return []

    def setup_tunnel(self, serial: str, local_port: int, remote_socket: str = "scrcpy"):
        """Forwards a local port to the abstract socket on the device."""
        device = adb.device(serial=serial)
        device.forward(f"tcp:{local_port}", f"localabstract:{remote_socket}")
        logger.info(f"Forwarded tcp:{local_port} -> localabstract:{remote_socket}")

    def remove_tunnel(self, serial: str, local_port: int):
        """Removes the forwarded port."""
        try:
            device = adb.device(serial=serial)
            # adbutils might not have a direct remove forward by port in older versions,
            # but usually it's `adb forward --remove tcp:PORT`
            # Using subprocess for safety if adbutils is missing specifics
            subprocess.run(["adb", "-s", serial, "forward", "--remove", f"tcp:{local_port}"], check=False)
        except Exception as e:
            logger.error(f"Error removing tunnel: {e}")

    def push_server(self, serial: str):
        """Pushes the scrcpy server jar to the device."""
        device = adb.device(serial=serial)
        remote_path = "/data/local/tmp/scrcpy-server.jar"
        logger.info(f"Pushing {self.server_path} to {remote_path} on {serial}")
        device.sync.push(self.server_path, remote_path)
        return remote_path

    def start_server(self, serial: str, max_size: int = 1080, bit_rate: int = 8000000,
                     max_fps: int = 60, scid: str = "00000000", tunnel_forward: bool = True):
        """
        Starts the scrcpy server process on the device.
        Returns the subprocess (Popen) object.
        """
        # Arguments for Scrcpy Server v2.1
        # Order matters!
        cmd = [
            "adb", "-s", serial, "shell",
            "CLASSPATH=/data/local/tmp/scrcpy-server.jar",
            "app_process", "/", "com.genymobile.scrcpy.Server",
            "2.1", # Version
            "log_level=info",
            f"max_size={max_size}",
            f"video_bit_rate={bit_rate}",
            f"max_fps={max_fps}",
            "lock_video_orientation=-1",
            f"tunnel_forward={'true' if tunnel_forward else 'false'}",
            "control=true",
            "display_id=0",
            "show_touches=false",
            "stay_awake=true",
            "audio=false", # Disable audio for MVP to ensure video stability first, or enable if robust
            "scid=" + scid,
            "power_off_on_close=false",
            "clipboard_autosync=true",
            "downsize_on_error=true",
            "power_on=true",
            "send_device_meta=true",
            "send_frame_meta=true",
            "send_dummy_byte=true",
            "raw_stream=false"
        ]

        logger.info(f"Starting server: {' '.join(cmd)}")
        # We start it non-blocking
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return process

    def push_file(self, serial: str, local_path: str, remote_path: str = "/sdcard/Download/"):
        """Pushes a file to the device."""
        device = adb.device(serial=serial)
        filename = os.path.basename(local_path)
        final_path = remote_path.rstrip('/') + '/' + filename
        logger.info(f"Pushing {local_path} to {final_path}")
        device.sync.push(local_path, final_path)
        return final_path
