import asyncio
import os
import datetime
from typing import Callable, Awaitable
from src.data.database import add_video, update_video_metadata
from src.services.downloader import VideoDownloader
from src.ai.processor import AIProcessor

class ProcessingQueue:
    def __init__(self, downloader: VideoDownloader, ai_processor: AIProcessor, notification_callback: Callable[[int, dict], Awaitable[None]] = None):
        self.queue = asyncio.Queue()
        self.downloader = downloader
        self.ai = ai_processor
        self.notification_callback = notification_callback
        self.is_processing = False

    async def add_to_queue(self, url: str, user_id: int, channel_id: int):
        await self.queue.put((url, user_id, channel_id))
        print(f"Added {url} to queue. Position: {self.queue.qsize()}")
        
        if not self.is_processing:
            asyncio.create_task(self.process_queue())

    async def process_queue(self):
        self.is_processing = True
        while not self.queue.empty():
            url, user_id, channel_id = await self.queue.get()
            try:
                await self.process_video(url, channel_id)
            except Exception as e:
                print(f"Error processing {url}: {e}")
            finally:
                self.queue.task_done()
        self.is_processing = False

    async def process_video(self, url: str, channel_id: int):
        # Create logs folder if it doesn't exist
        logs_dir = "logs"
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)

        # Get current date for log filename
        today = datetime.date.today().isoformat()
        log_filename = f"log({today}).txt"
        log_path = os.path.join(logs_dir, log_filename)

        # Log command start
        start_time = datetime.datetime.now()
        with open(log_path, "a", encoding="utf-8") as log_file:
            log_file.write(f"{start_time} - Starting process_video command for URL: {url}\n")

        print(f"Processing video: {url}")

        dummy_id = await add_video("processing", url, "", "", "", "")

        try:
            local_path = await self.downloader.download_video(url, dummy_id)

            transcript_data = await asyncio.to_thread(self.ai.transcribe, local_path)
            transcript_text = transcript_data["text"]
            language = transcript_data.get("language", "en")

            meta = await asyncio.to_thread(self.ai.generate_metadata, transcript_text, language)

            await update_video_metadata(
                dummy_id,
                local_path,
                transcript_text,
                meta['summary'],
                meta['title'],
                meta['keywords']
            )

            print(f"Finished processing video {dummy_id}")

            if self.notification_callback:
                info = {
                    "id": dummy_id,
                    "title": meta['title'],
                    "summary": meta['summary']
                }
                await self.notification_callback(channel_id, info)

            # Log command end
            end_time = datetime.datetime.now()
            with open(log_path, "a", encoding="utf-8") as log_file:
                log_file.write(f"{end_time} - Finished process_video command for URL: {url}, Video ID: {dummy_id}\n")

        except Exception as e:
            # Log error
            error_time = datetime.datetime.now()
            with open(log_path, "a", encoding="utf-8") as log_file:
                log_file.write(f"{error_time} - Error in process_video command for URL: {url}, Video ID: {dummy_id} - {e}\n")
            print(f"Failed to process video {dummy_id}: {e}")

    async def reprocess_video(self, video_id: int, channel_id: int):
        # Create logs folder if it doesn't exist
        logs_dir = "logs"
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)

        # Get current date for log filename
        today = datetime.date.today().isoformat()
        log_filename = f"log({today}).txt"
        log_path = os.path.join(logs_dir, log_filename)

        # Log command start
        start_time = datetime.datetime.now()
        with open(log_path, "a", encoding="utf-8") as log_file:
            log_file.write(f"{start_time} - Starting reprocess_video command for Video ID: {video_id}\n")

        print(f"Reprocessing video ID: {video_id}")

        # We need to import get_video_by_id inside or at top.
        # It is imported at top.
        from src.data.database import get_video_by_id

        vid = await get_video_by_id(video_id)
        if not vid:
            print(f"Video {video_id} not found.")
            # Log error
            error_time = datetime.datetime.now()
            with open(log_path, "a", encoding="utf-8") as log_file:
                log_file.write(f"{error_time} - Video {video_id} not found\n")
            return

        if not os.path.exists(vid.local_path):
             print(f"File not found: {vid.local_path}. Attempting re-download from {vid.original_url}...")
             if vid.original_url:
                 try:
                    # Attempt to re-download, create folder if needed
                    new_path = await self.downloader.download_video(vid.original_url, video_id, create_folder=True)
                    # Update the video object's local path just in case it changed (though download_video uses ID)
                    # We don't update DB here yet, we will update it at the end along with metadata
                    vid.local_path = new_path
                 except Exception as dl_error:
                    print(f"Failed to re-download video {video_id}: {dl_error}")
                    if self.notification_callback:
                        await self.notification_callback(channel_id, {"id": video_id, "title": "Error", "summary": f"❌ Could not redownload video: {dl_error}"})
                    # Log error
                    error_time = datetime.datetime.now()
                    with open(log_path, "a", encoding="utf-8") as log_file:
                        log_file.write(f"{error_time} - Failed to re-download video {video_id}: {dl_error}\n")
                    return
             else:
                 print(f"No URL available to re-download video {video_id}.")
                 if self.notification_callback:
                     await self.notification_callback(channel_id, {"id": video_id, "title": "Error", "summary": "❌ No URL available to re-download video"})
                 # Log error
                 error_time = datetime.datetime.now()
                 with open(log_path, "a", encoding="utf-8") as log_file:
                     log_file.write(f"{error_time} - No URL available to re-download video {video_id}\n")
                 return

        try:
            transcript_data = await asyncio.to_thread(self.ai.transcribe, vid.local_path)
            transcript_text = transcript_data["text"]
            language = transcript_data.get("language", "en")

            meta = await asyncio.to_thread(self.ai.generate_metadata, transcript_text, language)

            await update_video_metadata(
                video_id,
                vid.local_path,
                transcript_text,
                meta['summary'],
                meta['title'],
                meta['keywords']
            )

            print(f"Finished reprocessing video {video_id}")

            if self.notification_callback:
                info = {
                    "id": video_id,
                    "title": meta['title'],
                    "summary": '🔄 (Remake) ' + meta['summary']
                }
                await self.notification_callback(channel_id, info)

            # Log command end
            end_time = datetime.datetime.now()
            with open(log_path, "a", encoding="utf-8") as log_file:
                log_file.write(f"{end_time} - Finished reprocess_video command for Video ID: {video_id}\n")

        except Exception as e:
            # Log error
            error_time = datetime.datetime.now()
            with open(log_path, "a", encoding="utf-8") as log_file:
                log_file.write(f"{error_time} - Error in reprocess_video command for Video ID: {video_id} - {e}\n")
            print(f"Failed to reprocess video {video_id}: {e}")
