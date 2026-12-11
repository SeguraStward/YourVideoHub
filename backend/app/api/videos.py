from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response, status
from pydantic import BaseModel, Field

from app.api.dependencies import UseCasesDep
from app.application.videos import LibraryItem, VideoFilter
from app.domain.video import PlaybackMode
from app.domain.video_url import Provider
from app.domain.watch_progress import WatchProgress

router = APIRouter(prefix="/videos", tags=["videos"])


class AddVideoRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048, examples=["https://youtu.be/dQw4w9WgXcQ"])
    mode: Literal["embed"] = "embed"  # "download" arrives in M5


class SaveProgressRequest(BaseModel):
    # allow_inf_nan=False: JSON parsers accept "NaN"/"Infinity", which are not positions.
    position_seconds: float = Field(allow_inf_nan=False, examples=[120.5])
    duration_seconds: float = Field(gt=0, allow_inf_nan=False, examples=[600])


class ProgressResponse(BaseModel):
    position_seconds: float
    duration_seconds: float
    completed: bool
    resume_position_seconds: float = Field(
        description="Where playback should start: 0 when completed or within the last 5 s."
    )
    updated_at: datetime

    @classmethod
    def from_entity(cls, progress: WatchProgress) -> "ProgressResponse":
        return cls(
            position_seconds=progress.position_seconds,
            duration_seconds=progress.duration_seconds,
            completed=progress.completed,
            resume_position_seconds=progress.resume_position,
            updated_at=progress.updated_at,
        )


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
    progress: ProgressResponse | None

    @classmethod
    def from_item(cls, item: LibraryItem) -> "VideoResponse":
        video = item.video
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
            progress=None if item.progress is None else ProgressResponse.from_entity(item.progress),
        )


class VideoList(BaseModel):
    items: list[VideoResponse]


@router.post("", status_code=status.HTTP_201_CREATED)
def add_video(body: AddVideoRequest, use_cases: UseCasesDep) -> VideoResponse:
    return VideoResponse.from_item(LibraryItem(use_cases.add_video(body.url), progress=None))


@router.get("")
def list_videos(
    use_cases: UseCasesDep,
    filter: Annotated[
        VideoFilter | None,
        Query(description="`continue`: started and not completed, most recently watched first."),
    ] = None,
) -> VideoList:
    return VideoList(
        items=[VideoResponse.from_item(item) for item in use_cases.list_videos(filter)]
    )


@router.get("/{video_id}")
def get_video(video_id: UUID, use_cases: UseCasesDep) -> VideoResponse:
    return VideoResponse.from_item(use_cases.get_video(video_id))


@router.put("/{video_id}/progress", status_code=status.HTTP_204_NO_CONTENT)
def save_progress(video_id: UUID, body: SaveProgressRequest, use_cases: UseCasesDep) -> Response:
    use_cases.save_progress(video_id, body.position_seconds, body.duration_seconds)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
