import enum
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict
# =========================== YOUTUBE SEARCH SCHEMAS ===========================

class YouTubeSearchResult(BaseModel):
    """YouTube search result schema."""
    youtube_id: str
    title: str
    artist: str
    duration: int  # Duration in seconds
    thumbnail_url: str

class YouTubeSearchRequest(BaseModel):
    """YouTube search request schema."""
    query: str = Field(..., min_length=1, max_length=200)
    limit: int = Field(10, ge=1, le=50)  # Default 10, min 1, max 50

class YouTubeDownloadRequest(BaseModel):
    """YouTube download request schema."""
    youtube_id: str = Field(..., min_length=11, max_length=11)