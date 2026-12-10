"""Interfaces the use cases need. Adapters implement them (ADR-0002, SPEC §7)."""

from typing import Protocol

from app.domain.video import Video, VideoMetadata
from app.domain.video_url import Provider, VideoRef


class VideoRepository(Protocol):
    def get_by_ref(self, provider: Provider, external_id: str) -> Video | None: ...

    def add(self, video: Video) -> None:
        """Store a new video. Raises DuplicateVideoError if it already exists."""
        ...

    def list_recent(self) -> list[Video]: ...


class MetadataFetcher(Protocol):
    def fetch(self, ref: VideoRef) -> VideoMetadata:
        """Raises VideoUnavailableError or ExternalServiceError."""
        ...
