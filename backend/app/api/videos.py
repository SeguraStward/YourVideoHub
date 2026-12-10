from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.api.dependencies import UseCasesDep
from app.domain.video import PlaybackMode, Video
from app.domain.video_url import Provider

router = APIRouter(prefix="/videos", tags=["videos"])


class AddVideoRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048, examples=["https://youtu.be/dQw4w9WgXcQ"])
    mode: Literal["embed"] = "embed"  # "download" arrives in M5


class VideoResponse(BaseModel):
    id: UUID
    provider: Provider
    external_id: str
    source_url: str
    title: str
    channel: str
    thumbnail_url: str | None
    duration_seconds: float | None
    playback_mode: PlaybackMode
    created_at: datetime

    @classmethod
    def from_entity(cls, video: Video) -> "VideoResponse":
        return cls(
            id=video.id,
            provider=video.provider,
            external_id=video.external_id,
            source_url=video.source_url,
            title=video.title,
            channel=video.channel,
            thumbnail_url=video.thumbnail_url,
            duration_seconds=video.duration_seconds,
            playback_mode=video.playback_mode,
            created_at=video.created_at,
        )


class VideoList(BaseModel):
    items: list[VideoResponse]


@router.post("", status_code=status.HTTP_201_CREATED)
def add_video(body: AddVideoRequest, use_cases: UseCasesDep) -> VideoResponse:
    return VideoResponse.from_entity(use_cases.add_video(body.url))


@router.get("")
def list_videos(use_cases: UseCasesDep) -> VideoList:
    return VideoList(items=[VideoResponse.from_entity(v) for v in use_cases.list_videos()])
