"""Interfaces the use cases need. Adapters implement them (ADR-0002, SPEC §7)."""

from collections.abc import Iterable
from typing import Protocol
from uuid import UUID

from app.domain.note import Note
from app.domain.video import Video, VideoMetadata
from app.domain.video_url import Provider, VideoRef
from app.domain.watch_progress import WatchProgress


class VideoRepository(Protocol):
    def get(self, video_id: UUID) -> Video | None: ...

    def get_by_ref(self, provider: Provider, external_id: str) -> Video | None: ...

    def add(self, video: Video) -> None:
        """Store a new video. Raises DuplicateVideoError if it already exists."""
        ...

    def list_recent(self) -> list[Video]: ...

    def set_duration(self, video_id: UUID, duration_seconds: float) -> None:
        """Store the duration the player reported (oEmbed does not provide it)."""
        ...


class WatchProgressRepository(Protocol):
    def get(self, video_id: UUID) -> WatchProgress | None: ...

    def get_many(self, video_ids: Iterable[UUID]) -> dict[UUID, WatchProgress]:
        """Progress for the given videos; videos never played are left out."""
        ...

    def save(self, progress: WatchProgress) -> None:
        """Insert or replace the progress of one video. The video must exist."""
        ...

    def list_in_progress(self) -> list[WatchProgress]:
        """Continue watching: position > 0 and not completed, most recently saved first."""
        ...


class NoteRepository(Protocol):
    def get(self, note_id: UUID) -> Note | None: ...

    def add(self, note: Note) -> None: ...

    def update(self, note: Note) -> None:
        """Replace a stored note with its edited version. The note must exist."""
        ...

    def delete(self, note_id: UUID) -> None: ...

    def list_for_video(self, video_id: UUID) -> list[Note]:
        """US-5 order: general notes first, then by timestamp, ties oldest first."""
        ...


class MetadataFetcher(Protocol):
    def fetch(self, ref: VideoRef) -> VideoMetadata:
        """Raises VideoUnavailableError or ExternalServiceError."""
        ...
