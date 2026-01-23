import os
import urllib.request
import sys

SERVER_URL = "https://github.com/Genymobile/scrcpy/releases/download/v2.1/scrcpy-server-v2.1"
TARGET_DIR = os.path.join(os.path.dirname(__file__), "resources")
TARGET_FILE = os.path.join(TARGET_DIR, "scrcpy-server.jar")

def download_server():
    if not os.path.exists(TARGET_DIR):
        os.makedirs(TARGET_DIR)

    print(f"Downloading scrcpy-server from {SERVER_URL}...")
    try:
        urllib.request.urlretrieve(SERVER_URL, TARGET_FILE)
        print(f"Download complete: {TARGET_FILE}")
    except Exception as e:
        print(f"Failed to download server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    download_server()
