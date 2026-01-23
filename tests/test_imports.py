import sys
import os
import unittest

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

class TestImports(unittest.TestCase):
    def test_adb_service_import(self):
        from src.services.adb_service import AdbService
        # Check if we can instantiate (it checks for jar existence)
        try:
            service = AdbService()
            self.assertIsNotNone(service)
        except FileNotFoundError:
            # If jar is missing, it should raise
            pass

    def test_client_import(self):
        from src.core.client import ScrcpyClient
        client = ScrcpyClient()
        self.assertIsNotNone(client)

    def test_decoder_import(self):
        from src.core.video_decoder import VideoDecoder
        decoder = VideoDecoder()
        self.assertIsNotNone(decoder)

    def test_input_controller_import(self):
        from src.core.input_controller import InputController
        # Mock socket
        import socket
        sock = socket.socket()
        controller = InputController(sock)
        self.assertIsNotNone(controller)

if __name__ == "__main__":
    unittest.main()
