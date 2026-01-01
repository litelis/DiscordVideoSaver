from aiohttp import web
import os

class WebServer:
    def __init__(self, host: str = '0.0.0.0', port: int = 8080, download_dir: str = "downloads"):
        self.host = host
        self.port = port
        self.download_dir = os.path.abspath(download_dir)
        self.app = web.Application()
        self.setup_routes()
        self.runner = None

    def setup_routes(self):
        self.app.router.add_static('/files', self.download_dir, show_index=True)

    async def start(self):
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, self.host, self.port)
        await site.start()
        print(f"Web server started on http://{self.host}:{self.port}")

    async def stop(self):
        if self.runner:
            await self.runner.cleanup()
