import aiosqlite
import datetime
from dataclasses import dataclass
from typing import Optional, List

# Adjusted path to be relative to root if needed, or absolute. 
# Using a fixed filename "videos.db" in the CWD (Root) is best.
DB_PATH = "videos.db"

@dataclass
class VideoRecord:
    id: int
    local_path: str
    original_url: str
    transcript: str
    summary: str
    title: str
    keywords: str
    created_at: datetime.datetime

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                local_path TEXT NOT NULL,
                original_url TEXT,
                transcript TEXT,
                summary TEXT,
                title TEXT,
                keywords TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def add_video(local_path: str, original_url: str, transcript: str, summary: str, title: str, keywords: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO videos (local_path, original_url, transcript, summary, title, keywords)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (local_path, original_url, transcript, summary, title, keywords))
        await db.commit()
        return cursor.lastrowid

async def update_video_metadata(video_id: int, local_path: str, transcript: str, summary: str, title: str, keywords: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE videos 
            SET local_path = ?, transcript = ?, summary = ?, title = ?, keywords = ?
            WHERE id = ?
        """, (local_path, transcript, summary, title, keywords, video_id))
        await db.commit()

async def get_video_by_id(video_id: int) -> Optional[VideoRecord]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM videos WHERE id = ?", (video_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return VideoRecord(
                    id=row['id'],
                    local_path=row['local_path'],
                    original_url=row['original_url'],
                    transcript=row['transcript'],
                    summary=row['summary'],
                    title=row['title'],
                    keywords=row['keywords'],
                    created_at=row['created_at']
                )
    return None

async def search_videos(query: str) -> List[VideoRecord]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        sql_query = f"%{query}%"
        async with db.execute("""
            SELECT * FROM videos 
            WHERE title LIKE ? OR summary LIKE ? OR keywords LIKE ?
            ORDER BY created_at DESC
        """, (sql_query, sql_query, sql_query)) as cursor:
            rows = await cursor.fetchall()
            return [VideoRecord(
                id=row['id'],
                local_path=row['local_path'],
                original_url=row['original_url'],
                transcript=row['transcript'],
                summary=row['summary'],
                title=row['title'],
                keywords=row['keywords'],
                created_at=row['created_at']
            ) for row in rows]
