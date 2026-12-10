"""The Video entity (glossary: Video)."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from app.domain.video_url import Provider, VideoRef


@dataclass(frozen=True, slots=True)
class VideoMetadata:
    """What a provider tells us about a video before we store it."""

    title: str
    channel: str
    thumbnail_url: str | None


class PlaybackMode(StrEnum):
    """Derived, never stored (glossary: Playback mode)."""

    EMBEDDED = "embedded"


@dataclass(frozen=True, slots=True)
class Video:
    id: UUID
    provider: Provider
    external_id: str
    source_url: str
    title: str
    channel: str
    thumbnail_url: str | None
    duration_seconds: float | None
    created_at: datetime

    @property
    def playback_mode(self) -> PlaybackMode:
        # M2 only has embedded videos; `local` arrives with downloads (M5/M6).
        return PlaybackMode.EMBEDDED

    @classmethod
    def create(
        cls, id: UUID, ref: VideoRef, metadata: VideoMetadata, created_at: datetime
    ) -> "Video":
        return cls(
            id=id,
            provider=ref.provider,
            external_id=ref.external_id,
            source_url=ref.canonical_url,
            title=metadata.title,
            channel=metadata.channel,
            thumbnail_url=metadata.thumbnail_url,
            duration_seconds=None,
            created_at=created_at,
        )
