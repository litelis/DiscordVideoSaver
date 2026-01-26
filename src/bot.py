import discord
from discord import app_commands
from discord.ext import commands
import os
import json
import asyncio
import logging
from typing import Optional

# Updated Imports
from src.data.database import init_db, get_video_by_id, search_videos
from src.network.tunnel import TunnelManager
from src.network.server import WebServer
from src.ai.processor import AIProcessor
from src.services.downloader import VideoDownloader
from src.services.queue_manager import ProcessingQueue

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DiscordBot")

def start_bot():
    # Load Config (assuming running from root)
    if not os.path.exists("config.json"):
        print("config.json not found! Please run install.py first.")
        return

    with open("config.json", "r") as f:
        config = json.load(f)

    DISCORD_TOKEN = config["DISCORD_TOKEN"]
    AUTHORIZED_USER_IDS = config["AUTHORIZED_USER_IDS"]
    PORT = config.get("PORT", 8080)
    SERVE_HOST = config.get("SERVE_HOST", "serveo.net")
    OLLAMA_MODEL = config.get("OLLAMA_MODEL", "llama3.2")
    OLLAMA_BASE_URL = config.get("OLLAMA_BASE_URL", "http://localhost:11434")

    if DISCORD_TOKEN == "YOUR_TOKEN_HERE" or not DISCORD_TOKEN:
        print("Please configure your DISCORD_TOKEN in config.json")
        return

    # Bot Setup
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix="!", intents=intents)

    # Context Containers (using a simple class or globals, sticking to globals for simplicity in this scope)
    # But since we are inside a function, we need to pass these or attach to bot.
    # Attaching to bot is cleaner.
    bot.tunnel_manager = None
    bot.web_server = None
    bot.processing_queue = None

    @bot.event
    async def on_ready():
        logger.info(f"Logged in as {bot.user} (ID: {bot.user.id})")
        
        await init_db()
        
        # Define callback for queue notifications
        async def notify_completion(channel_id: int, info: dict):
            try:
                channel = bot.get_channel(channel_id)
                if not channel:
                    channel = await bot.fetch_channel(channel_id)
                
                if channel:
                    embed = discord.Embed(
                        title="✅ Video Processed Successfully",
                        color=discord.Color.green()
                    )
                    embed.add_field(name="ID", value=str(info['id']), inline=True)
                    embed.add_field(name="Title", value=info['title'], inline=True)
                    embed.add_field(name="Summary", value=info['summary'][:1024], inline=False)
                    embed.set_footer(text="Use /video to search or /videoid to download")
                    
                    await channel.send(content=f"<#{channel_id}> Processing Complete!", embed=embed)
            except Exception as e:
                logger.error(f"Failed to send notification: {e}")

        downloader = VideoDownloader("downloads")
        ai_processor = AIProcessor(ollama_model=OLLAMA_MODEL, ollama_base_url=OLLAMA_BASE_URL)
        bot.processing_queue = ProcessingQueue(downloader, ai_processor, notification_callback=notify_completion)
        
        bot.web_server = WebServer(port=PORT, download_dir="downloads")
        await bot.web_server.start()
        
        bot.tunnel_manager = TunnelManager(port=PORT)
        await bot.tunnel_manager.start()
        
        try:
            synced = await bot.tree.sync()
            logger.info(f"Synced {len(synced)} command(s)")
        except Exception as e:
            logger.error(f"Failed to sync commands: {e}")

    class VideoSearchView(discord.ui.View):
        def __init__(self, results, query, bot, per_page=5):
            super().__init__(timeout=300)  # 5 minutes timeout
            self.results = results
            self.query = query
            self.bot = bot
            self.per_page = per_page
            self.current_page = 0
            self.total_pages = (len(results) + per_page - 1) // per_page
            self.update_buttons()

        def update_buttons(self):
            # Get the buttons (they are added by the decorators)
            for child in self.children:
                if child.label == "Previous":
                    child.disabled = self.current_page == 0
                elif child.label == "Next":
                    child.disabled = self.current_page >= self.total_pages - 1

        def get_embed(self):
            embed = discord.Embed(title=f"Search Results for: '{self.query}' (Page {self.current_page + 1}/{self.total_pages})", color=discord.Color.blue())
            start = self.current_page * self.per_page
            end = start + self.per_page
            for vid in self.results[start:end]:
                filename = os.path.basename(vid.local_path)
                if self.bot.tunnel_manager and self.bot.tunnel_manager.public_url:
                    public_link = f"{self.bot.tunnel_manager.public_url}/files/{vid.id}/{filename}"
                else:
                    public_link = "Tunnel not ready"
                title_truncated = (vid.title[:200] + '...') if len(vid.title) > 200 else vid.title
                field_name = f"{title_truncated} (ID: {vid.id})"
                summary_preview = (vid.summary[:200] + '...') if len(vid.summary) > 200 else vid.summary
                embed.add_field(
                    name=field_name,
                    value=f"{summary_preview}\n[Watch Video]({public_link})",
                    inline=False
                )
            embed.set_footer(text="Use /videoid <id> to see full details.")
            return embed

        @discord.ui.button(label="Previous", style=discord.ButtonStyle.primary)
        async def previous_button(self, interaction: discord.Interaction, button: discord.ui.Button):
            self.current_page -= 1
            self.update_buttons()
            embed = self.get_embed()
            await interaction.response.edit_message(embed=embed, view=self)

        @discord.ui.button(label="Next", style=discord.ButtonStyle.primary)
        async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button):
            self.current_page += 1
            self.update_buttons()
            embed = self.get_embed()
            await interaction.response.edit_message(embed=embed, view=self)

    @bot.event
    async def on_message(message: discord.Message):
        if message.author == bot.user:
            return

        if "instagram.com" in message.content and message.author.id in AUTHORIZED_USER_IDS:
            urls = [word for word in message.content.split() if "instagram.com" in word]
            for url in urls:
                logger.info(f"Found Instagram link from authorized user: {url}")
                
                # Send Received Message
                await message.reply(f"📥 **Video Received!**\nAdded to queue. I'll notify you when it's ready.")
                
                await bot.processing_queue.add_to_queue(url, message.author.id, message.channel.id)

        await bot.process_commands(message)

    @bot.tree.command(name="video", description="Search processed videos by keywords or content")
    @app_commands.describe(query="What are you looking for?")
    async def search_video(interaction: discord.Interaction, query: str):
        await interaction.response.defer()

        results = await search_videos(query)

        if not results:
            await interaction.followup.send(f"No videos found matching: '{query}'")
            return

<<<<<<< HEAD
        embed = discord.Embed(title=f"Search Results for: '{query}'", color=discord.Color.blue())
        
        for vid in results[:5]:
            filename = os.path.basename(vid.local_path)
            if bot.tunnel_manager and bot.tunnel_manager.public_url:
                public_link = f"{bot.tunnel_manager.public_url}/files/{vid.id}/{filename}"
            else:
                public_link = "Tunnel not ready"

            # Truncate title to avoid exceeding Discord's 256 char limit for field names
            title_truncated = (vid.title[:200] + '...') if len(vid.title) > 200 else vid.title
            field_name = f"{title_truncated} (ID: {vid.id})"

            # Truncate summary to average length to avoid limits
            summary_preview = (vid.summary[:200] + '...') if len(vid.summary) > 200 else vid.summary

            embed.add_field(
                name=field_name,
                value=f"{summary_preview}\n[Watch Video]({public_link})",
                inline=False
            )
            
        embed.set_footer(text="Use /videoid <id> to see full details.")
        await interaction.followup.send(embed=embed)
=======
        if len(results) <= 5:
            embed = discord.Embed(title=f"Search Results for: '{query}'", color=discord.Color.blue())

            for vid in results:
                filename = os.path.basename(vid.local_path)
                if bot.tunnel_manager and bot.tunnel_manager.public_url:
                    public_link = f"{bot.tunnel_manager.public_url}/files/{vid.id}/{filename}"
                else:
                    public_link = "Tunnel not ready"

                # Truncate title to avoid exceeding Discord's 256 char limit for field names
                title_truncated = (vid.title[:200] + '...') if len(vid.title) > 200 else vid.title
                field_name = f"{title_truncated} (ID: {vid.id})"

                # Truncate summary to average length to avoid limits
                summary_preview = (vid.summary[:200] + '...') if len(vid.summary) > 200 else vid.summary

                embed.add_field(
                    name=field_name,
                    value=f"{summary_preview}\n[Watch Video]({public_link})",
                    inline=False
                )

            embed.set_footer(text="Use /videoid <id> to see full details.")
            await interaction.followup.send(embed=embed)
        else:
            view = VideoSearchView(results, query, bot)
            embed = view.get_embed()
            await interaction.followup.send(embed=embed, view=view)
>>>>>>> rama-temporal

    @bot.tree.command(name="videoid", description="Get a video by its ID")
    @app_commands.describe(id="The ID of the video")
    async def get_video_id(interaction: discord.Interaction, id: int):
        await interaction.response.defer()
        
        vid = await get_video_by_id(id)
        if not vid:
            await interaction.followup.send(f"Video with ID {id} not found.")
            return
            
        filename = os.path.basename(vid.local_path)
        if bot.tunnel_manager and bot.tunnel_manager.public_url:
            public_link = f"{bot.tunnel_manager.public_url}/files/{filename}"
            download_link = f"[Download Video]({public_link})"
        else:
            public_link = "Tunnel not ready"
            download_link = "Tunnel not ready"
            
        embed = discord.Embed(title=f"Video ID: {vid.id}", description=vid.summary)
        embed.add_field(name="Title", value=vid.title, inline=False)
        embed.add_field(name="Original URL", value=vid.original_url, inline=False)
        embed.add_field(name="Direct Link", value=public_link, inline=False)
        
        await interaction.followup.send(content=download_link, embed=embed)

    @bot.tree.command(name="videosend", description="Send the video file directly to Discord")
    @app_commands.describe(id="The ID of the video to send")
    async def send_video_file(interaction: discord.Interaction, id: int):
        await interaction.response.defer()
        
        vid = await get_video_by_id(id)
        if not vid:
            await interaction.followup.send(f"Video with ID {id} not found.")
            return
            
        if not os.path.exists(vid.local_path):
            await interaction.followup.send(f"File not found on server: {vid.local_path}")
            return
            
        # Check file size (Discord limit approx 8MB for non-nitro, higher for nitro)
        # We try to send it, and catch exception if it fails
        try:
             await interaction.followup.send(content=f"🎥 **Video ID: {id}**", file=discord.File(vid.local_path))
        except discord.HTTPException as e:
            if e.status == 413:
                 await interaction.followup.send(f"❌ Video file is too large for Discord to upload directly. Please use `/videoid {id}` to get the download link.")
            else:
                 await interaction.followup.send(f"❌ Failed to send video: {e}")

    @bot.tree.command(name="remake", description="Re-process videos by Ids (Authorized users only)")
    @app_commands.describe(ids="Comma-separated list of Video IDs")
    async def remake_videos(interaction: discord.Interaction, ids: str):
        if interaction.user.id not in AUTHORIZED_USER_IDS:
             await interaction.response.send_message("❌ You are not authorized to use this command.", ephemeral=True)
             return

        await interaction.response.defer()
        
        id_list = [int(x.strip()) for x in ids.split(',') if x.strip().isdigit()]
        
        if not id_list:
            await interaction.followup.send("⚠️ No valid IDs provided.")
            return

        await interaction.followup.send(f"🔄 Starting remake for IDs: {id_list}")
        
        for vid_id in id_list:
             # Process sequentially to avoid AI model conflicts
             try:
                 await bot.processing_queue.reprocess_video(vid_id, interaction.channel_id)
             except Exception as e:
                 logger.error(f"Error in remake loop for {vid_id}: {e}")
                 await interaction.followup.send(f"⚠️ Error re-processing video {vid_id}.")

    bot.run(DISCORD_TOKEN)
