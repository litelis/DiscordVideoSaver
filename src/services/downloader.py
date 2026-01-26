import yt_dlp
import os
import asyncio

class VideoDownloader:
    def __init__(self, download_base_path: str = "downloads"):
        self.download_base_path = download_base_path
        if not os.path.exists(download_base_path):
            os.makedirs(download_base_path)

    async def download_video(self, url: str, video_id: int, create_folder: bool = True) -> str:
        video_folder = os.path.join(self.download_base_path, str(video_id))
        if not os.path.exists(video_folder):
            if create_folder:
                os.makedirs(video_folder)
            else:
                raise FileNotFoundError(f"Video folder {video_folder} does not exist and create_folder is False")

        output_template = os.path.join(video_folder, 'video.%(ext)s')

        ydl_opts = {
            'outtmpl': output_template,
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'noplaylist': True,
            'quiet': True,
        }

        loop = asyncio.get_running_loop()
        
        def _download():
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
                info = ydl.extract_info(url, download=False)
                filename = ydl.prepare_filename(info)
                return filename

        try:
            filename = await loop.run_in_executor(None, _download)
            return os.path.abspath(filename)
        except Exception as e:
            print(f"Error downloading video: {e}")
            raise e
