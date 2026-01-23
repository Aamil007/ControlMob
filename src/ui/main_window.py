import sys
import threading
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QComboBox, QPushButton, QLabel, QMessageBox, QStatusBar)
from PyQt6.QtCore import pyqtSlot, Qt
from PyQt6.QtGui import QImage

from src.services.adb_service import AdbService
from src.core.client import ScrcpyClient
from src.ui.video_widget import VideoWidget

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyQt Scrcpy Client")
        self.resize(1000, 600)

        # Services
        self.adb_service = AdbService()
        self.client = None
        self.current_serial = None
        self.server_process = None

        # UI Components
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar / Controls
        self.controls_layout = QHBoxLayout()
        self.controls_layout.setContentsMargins(10, 10, 10, 10)

        self.device_combo = QComboBox()
        self.refresh_btn = QPushButton("Refresh Devices")
        self.connect_btn = QPushButton("Connect")

        self.controls_layout.addWidget(QLabel("Device:"))
        self.controls_layout.addWidget(self.device_combo, 1)
        self.controls_layout.addWidget(self.refresh_btn)
        self.controls_layout.addWidget(self.connect_btn)

        self.layout.addLayout(self.controls_layout)

        # Video Area
        self.video_widget = VideoWidget()
        self.layout.addWidget(self.video_widget, 1)

        # Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        # Signals
        self.refresh_btn.clicked.connect(self.refresh_devices)
        self.connect_btn.clicked.connect(self.toggle_connection)
        self.video_widget.file_dropped.connect(self.on_file_dropped)

        # Initial Refresh
        self.refresh_devices()

    @pyqtSlot(str)
    def on_file_dropped(self, file_path):
        if not self.current_serial or not self.client:
            QMessageBox.warning(self, "Not Connected", "Please connect to a device first.")
            return

        self.status_bar.showMessage(f"Transferring {file_path}...")
        # Run in thread to avoid UI freeze
        threading.Thread(target=self._transfer_file_thread, args=(file_path,), daemon=True).start()

    def _transfer_file_thread(self, file_path):
        try:
            target_path = self.adb_service.push_file(self.current_serial, file_path)
            from PyQt6.QtCore import QMetaObject, Q_ARG
            # Update UI on main thread (using lambda for simplicity here, or signals)
            # Since QStatusBar isn't thread safe directly, strictly speaking we should use invokeMethod or signals
            # But let's use a slot or simply invokeMethod if possible.
            # Using QTimer.singleShot(0, ...) is a common PyQt trick for thread hopping.

            def on_success():
                 self.status_bar.showMessage(f"File pushed to {target_path}")
                 QMessageBox.information(self, "Transfer Complete", f"File saved to:\n{target_path}")

            # Use invokeMethod to run on main thread
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, on_success)

        except Exception as e:
            def on_error():
                self.status_bar.showMessage(f"Transfer failed: {e}")
                QMessageBox.critical(self, "Transfer Error", str(e))
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, on_error)

    def refresh_devices(self):
        self.device_combo.clear()
        devices = self.adb_service.get_devices()
        for device in devices:
            self.device_combo.addItem(f"{device.serial} ({device.prop.get('ro.product.model', 'Unknown')})", device.serial)

        if self.device_combo.count() == 0:
            self.status_bar.showMessage("No devices found")
            self.connect_btn.setEnabled(False)
        else:
            self.status_bar.showMessage(f"Found {self.device_combo.count()} devices")
            self.connect_btn.setEnabled(True)

    def toggle_connection(self):
        if self.client:
            self.disconnect_device()
        else:
            self.connect_device()

    def connect_device(self):
        serial = self.device_combo.currentData()
        if not serial:
            return

        self.current_serial = serial
        self.controls_layout.setEnabled(False)
        self.status_bar.showMessage(f"Connecting to {serial}...")

        # Run connection logic in a separate thread to avoid freezing UI
        # (For MVP, we use a simple threading approach, but ideally Worker pattern)
        threading.Thread(target=self._connect_thread, args=(serial,), daemon=True).start()

    def _connect_thread(self, serial):
        try:
            # 1. Push Server
            self.adb_service.push_server(serial)

            # 2. Setup Tunnel
            # Scrcpy server v2.1 uses "scrcpy_{scid}" as the socket name
            scid = "00000000"
            remote_socket = f"scrcpy_{scid}"
            local_port = 27183 # TODO: Dynamic port allocation

            self.adb_service.remove_tunnel(serial, local_port) # Cleanup old
            self.adb_service.setup_tunnel(serial, local_port, remote_socket=remote_socket)

            # 3. Start Server
            self.server_process = self.adb_service.start_server(serial, scid=scid, tunnel_forward=True)

            # Give it a moment to start
            import time
            time.sleep(1.0) # Wait for server to listen

            # 4. Connect Client
            self.client = ScrcpyClient("127.0.0.1", local_port)
            self.client.video_thread.frame_ready.connect(self.on_frame_ready)
            self.client.video_thread.stream_stopped.connect(self.on_stream_stopped)
            self.client.start()

            # Update UI on main thread
            from PyQt6.QtCore import QMetaObject, Q_ARG
            QMetaObject.invokeMethod(self, "on_connected", Qt.ConnectionType.QueuedConnection)

        except Exception as e:
            print(f"Connection failed: {e}")
            # Handle error (emit signal to show error)
            # Simplified for MVP:
            pass

    @pyqtSlot()
    def on_connected(self):
        self.status_bar.showMessage(f"Connected to {self.current_serial}")
        self.connect_btn.setText("Disconnect")
        self.controls_layout.setEnabled(True)
        if self.client and self.client.controller:
            self.video_widget.set_controller(self.client.controller)

    def disconnect_device(self):
        if self.client:
            self.client.stop()
            self.client = None

        if self.server_process:
            self.server_process.terminate()
            self.server_process = None

        self.connect_btn.setText("Connect")
        self.status_bar.showMessage("Disconnected")
        self.video_widget.set_frame(None)

    @pyqtSlot(QImage, int, int)
    def on_frame_ready(self, image, width, height):
        self.video_widget.set_frame(image)

    @pyqtSlot()
    def on_stream_stopped(self):
        self.status_bar.showMessage("Stream stopped")
        self.disconnect_device()
