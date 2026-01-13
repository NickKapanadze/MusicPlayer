"""
Music routes
"""
from fastapi import APIRouter

from schemas import (
    YouTubeSearchRequest,
    YouTubeDownloadRequest
)
from Services.music_service import MusicService


router = APIRouter(
    prefix="/music",
    tags=["music"],
)

@router.post("/search/youtube", response_model=list)
async def search_youtube(
    req: YouTubeSearchRequest,
):
    """
    Search for music tracks based on a query string.
    """
    results = await MusicService.search_youtube(req.query, req.limit)
    return results

@router.post("/download/youtube", response_model=dict)
async def download_youtube(
    req: YouTubeDownloadRequest,
):
    """
    Download a YouTube track by its ID.
    """
    # Placeholder for download logic
    result = await MusicService.download_youtube(req.youtube_id)
    return result
