from typing import List

from Core.music import YouTubeSearcher, YouTubeDownloader

class MusicService:
    """Service for music-related operations."""
    @staticmethod
    async def search_youtube(query: str, limit: int = 10) -> List[dict]:
        """Search Youtube for tracks."""
        return await YouTubeSearcher.Search(query, limit)
    
    @staticmethod
    async def download_youtube(youtube_id: str) -> dict:
        """Download a YouTube track by its ID."""
        # Placeholder for actual download logic
        return await YouTubeDownloader.Download(youtube_id)
    