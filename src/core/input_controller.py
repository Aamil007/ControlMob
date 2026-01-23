import struct
import socket
import logging
from enum import IntEnum

logger = logging.getLogger("InputController")

class AndroidKey(IntEnum):
    KEYCODE_UNKNOWN = 0
    KEYCODE_HOME = 3
    KEYCODE_BACK = 4
    KEYCODE_ENTER = 66
    KEYCODE_ESCAPE = 111
    # Add more as needed

class InputController:
    def __init__(self, control_socket: socket.socket):
        self.sock = control_socket

    def _send(self, data: bytes):
        try:
            self.sock.sendall(data)
        except Exception as e:
            logger.error(f"Failed to send input event: {e}")

    def inject_keycode(self, action: int, keycode: int, repeat: int, meta_state: int):
        """
        action: 0=down, 1=up
        """
        msg_type = 0 # INJECT_KEYCODE
        data = struct.pack(">BBIII", msg_type, action, keycode, repeat, meta_state)
        self._send(data)

    def inject_touch(self, action: int, pointer_id: int, x: int, y: int, width: int, height: int, pressure: float, action_button: int, buttons: int):
        """
        action: AMOTION_EVENT_ACTION_... (0=DOWN, 1=UP, 2=MOVE)
        """
        msg_type = 2 # INJECT_TOUCH_EVENT

        # Position: X(4), Y(4), W(2), H(2)
        # Pressure: u16 fixed point (pressure * 65535)
        pressure_int = int(pressure * 65535) & 0xFFFF

        data = struct.pack(">BBQiiHHHII",
                           msg_type,
                           action,
                           pointer_id,
                           x, y, width, height, # Position
                           pressure_int,
                           action_button,
                           buttons)
        self._send(data)

    def inject_text(self, text: str):
        msg_type = 1 # INJECT_TEXT
        encoded = text.encode("utf-8")
        length = len(encoded)
        data = struct.pack(">BI", msg_type, length) + encoded
        self._send(data)

    def send_key(self, keycode: int):
        """Helper to send Down then Up."""
        self.inject_keycode(0, keycode, 0, 0) # Down
        self.inject_keycode(1, keycode, 0, 0) # Up
