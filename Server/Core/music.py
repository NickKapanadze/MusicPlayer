import asyncio
from typing import List, Tuple
import re

import config

import yt_dlp

class YouTubeSearcher:
    @staticmethod
    async def Search(query: str, limit: int = 10) -> List[dict]:
        """Search Youtube for tracks."""
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "default_search": "ytsearch",
        }

        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None,
                lambda: YouTubeSearcher._sync_search(query, limit, ydl_opts)
            )
            return results
        except Exception as e:
            print(f"Error during YouTube search: {e}")
            return []
        
    @staticmethod
    def _sync_search(query: str, limit: int, ydl_opts: dict) -> List[dict]:
        """Synchronous search using yt_dlp."""
        maximum_duration = config.settings.SEARCH_MAX_DURATION_RESULTS
        # Fetch more results to account for duration filtering
        fetch_limit = limit * 3  # Adjust multiplier as needed for efficiency
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            results = ydl.extract_info(f"ytsearch{fetch_limit}:{query}", download=False)

        search_results = []
        for entry in results.get("entries", []):
            try:
                title = entry.get("title", "Unknown Title")
                artist, track_name = YouTubeSearcher._parse_title(title)

                # Handle thumbnail extraction
                thumbnails = entry.get("thumbnails")
                thumbnail_url = None
                if thumbnails and isinstance(thumbnails, list) and thumbnails:
                    thumbnail_url = thumbnails[0].get("url")

                duration = entry.get("duration", 0)
                if duration <= maximum_duration:
                    search_results.append({
                        "youtube_id": entry.get("id"),
                        "title": track_name,
                        "artist": artist,
                        "duration": duration,
                        "thumbnail_url": thumbnail_url,
                    })
                    if len(search_results) >= limit:
                        break  # Stop once we have enough results
            except Exception as e:
                print(f"Error processing entry {entry.get('id')}: {e}")
                continue
        return search_results
    
    @staticmethod
    def _parse_title(title: str) -> Tuple[str, str]:
        """Parse the title to extract artist and track name."""
        # Handle "Artist - Title" format
        if " - " in title:
            parts = title.split(" - ", 1)
            return parts[0].strip(), parts[1].strip()
        
        # Handle "Title by Artist" format
        if " by " in title:
            parts = title.rsplit(" by ", 1)
            return parts[1].strip(), parts[0].strip()
        
        # Handle "Title (feat. Artist)" format
        if " (feat. " in title:
            main_part = title.split(" (feat. ", 1)[0]
            return "Unknown Artist", main_part.strip()
        
        # Handle "Title ft. Artist" format
        if " ft. " in title:
            main_part = title.split(" ft. ", 1)[0]
            return "Unknown Artist", main_part.strip()
        
        # Handle "Title feat. Artist" format
        if " feat. " in title:
            main_part = title.split(" feat. ", 1)[0]
            return "Unknown Artist", main_part.strip()
        
        return "Unknown Artist", title
    
class YouTubeDownloader:
    @staticmethod
    async def Download(youtube_id: str) -> dict:
        """Download a YouTube track by its ID."""
        # Placeholder for download logic
        await asyncio.sleep(1)  # Simulate async operation
        return {"status": "downloaded", "youtube_id": youtube_id}
    
    @staticmethod
    def _sync_download(youtube_id: str) -> dict:
        """Synchronous download logic (placeholder)."""
        ydl_opts = {
            "format": config.settings.DOWNLOAD_AUDIO_FORMAT,
            "outtmpl"
        }
        return {"status": "downloaded", "youtube_id": youtube_id}