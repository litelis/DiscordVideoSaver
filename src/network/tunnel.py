import asyncio
import re
import logging

logger = logging.getLogger("TunnelManager")

class TunnelManager:
    def __init__(self, port: int):
        self.port = port
        self.public_url = None
        self.process = None

    async def start(self):
        cmd = f"npx lt --port {self.port}"
        logger.info(f"Starting tunnel with command: {cmd}")

        self.process = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )

        asyncio.create_task(self._monitor_output())

    async def _monitor_output(self):
        while self.process.returncode is None:
            line = await self.process.stdout.readline()
            if not line:
                break

            decoded_line = line.decode().strip()
            # Match localtunnel URLs
            match = re.search(r"(https://[a-zA-Z0-9.-]+\.loca\.lt)", decoded_line)
            if match:
                self.public_url = match.group(1)
                logger.info(f"Tunnel established! Public URL: {self.public_url}")
                print(f"Tunnel established! Public URL: {self.public_url}")

    async def close(self):
        if self.process:
            self.process.terminate()
            await self.process.wait()
