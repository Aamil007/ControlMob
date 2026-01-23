# PyScrcpy - Professional Android Control Client

A high-performance, modular Python implementation of an Android control tool, powered by `scrcpy-server` and PyQt6.

## 🎯 Overview

PyScrcpy provides a professional-grade GUI to control your Android device from your PC. It leverages the battle-tested `scrcpy-server` (v2.1) for low-latency video streaming and input injection, wrapped in a modern, extensible Python application.

## 🚀 Features

*   **Zero-Lag Streaming**: High-performance H.264 decoding using `PyAV` (FFmpeg).
*   **Full Control**: Mouse and keyboard injection mapped directly to Android events.
    *   Left Click -> Tap
    *   Click & Drag -> Swipe
    *   Right Click -> Back
*   **Auto-Connect**: Automatically detects devices, pushes the server agent, and sets up ADB tunnels.
*   **Modular Architecture**: Built with clear separation of concerns (Core, UI, Services) for easy extension (e.g., Audio, Macros).

## 🛠️ Installation

### Prerequisites
*   Python 3.9+
*   ADB (Android Debug Bridge) installed and in your system PATH.
*   An Android device with "USB Debugging" enabled.

### Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/yourusername/pyscrcpy.git
    cd pyscrcpy
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Download the Scrcpy Server Binary:**
    This script downloads the required `scrcpy-server.jar` (v2.1) to the `resources/` folder.
    ```bash
    python setup.py
    ```

## 🎮 Usage

1.  Connect your Android device via USB.
2.  Run the application:
    ```bash
    python run.py
    ```
3.  Select your device from the dropdown and click **Connect**.

## 🏗️ Architecture

The project follows a clean, layered architecture:

*   **`src/core`**: Handles the heavy lifting.
    *   `client.py`: Manages the TCP socket connection and Scrcpy protocol handshake.
    *   `video_decoder.py`: Decodes raw H.264 packets into video frames.
    *   `input_controller.py`: Packs and injects mouse/keyboard events.
*   **`src/services`**: External system interactions.
    *   `adb_service.py`: Wrapper for `adbutils` to handle device discovery and port forwarding.
*   **`src/ui`**: PyQt6 frontend.
    *   `main_window.py`: Main application shell.
    *   `video_widget.py`: Specialized widget for rendering video frames and capturing mouse events.

## 📝 Roadmap

*   [ ] **Audio Support**: Enable audio capture and playback.
*   [ ] **Macro Recorder**: Record and replay input sequences.
*   [ ] **Multi-Device Support**: Tabbed interface for controlling multiple devices.
*   [ ] **Wireless Mode**: Easy toggle for TCP/IP ADB connection.

## 📄 License

This project is open-source. The `scrcpy-server` binary is a separate component developed by Genymobile and is subject to its own license (Apache 2.0).
