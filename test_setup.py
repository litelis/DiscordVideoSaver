import os
import json
import asyncio
import logging

# Set Hugging Face cache to local directory to avoid permission errors
os.environ["HF_HOME"] = os.path.abspath("models/.cache")

from src.network.tunnel import TunnelManager
from src.network.server import WebServer

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TestSetup")

async def test_setup():
    # Load Config
    if not os.path.exists("config.json"):
        print("config.json not found!")
        return

    with open("config.json", "r") as f:
        config = json.load(f)

    PORT = config.get("PORT", 8080)
    VSCODE_FORWARD_URL = config.get("VSCODE_FORWARD_URL", None)

    if not VSCODE_FORWARD_URL:
        print("VSCODE_FORWARD_URL not configured!")
        return

    print(f"Testing with PORT: {PORT}")
    print(f"VSCODE_FORWARD_URL: {VSCODE_FORWARD_URL}")

    # Start Web Server
    web_server = WebServer(port=PORT, download_dir="downloads")
    await web_server.start()

    # Start Tunnel Manager
    tunnel_manager = TunnelManager(port=PORT)
    await tunnel_manager.start()

    print("Setup complete. Press Ctrl+C to stop.")

    try:
        # Keep running
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        await web_server.stop()
        await tunnel_manager.close()

if __name__ == "__main__":
    asyncio.run(test_setup())
