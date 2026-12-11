"""In-memory adapters for unit tests (ADR-0009: fakes over mocks)."""

from collections.abc import Iterable
from dataclasses import replace
from uuid import UUID

from app.domain.errors import DuplicateVideoError
from app.domain.note import Note, sort_notes
from app.domain.video import Video
from app.domain.video_url import Provider
from app.domain.watch_progress import WatchProgress


class InMemoryVideoRepository:
    def __init__(self) -> None:
        self._videos: dict[UUID, Video] = {}

    def get(self, video_id: UUID) -> Video | None:
        return self._videos.get(video_id)

    def get_by_ref(self, provider: Provider, external_id: str) -> Video | None:
        return next(
            (
                v
                for v in self._videos.values()
                if v.provider == provider and v.external_id == external_id
            ),
            None,
        )

    def add(self, video: Video) -> None:
        existing = self.get_by_ref(video.provider, video.external_id)
        if existing is not None:
            raise DuplicateVideoError(existing.id)
        self._videos[video.id] = video

    def list_recent(self) -> list[Video]:
        return sorted(self._videos.values(), key=lambda v: v.created_at, reverse=True)

    def set_duration(self, video_id: UUID, duration_seconds: float) -> None:
        self._videos[video_id] = replace(self._videos[video_id], duration_seconds=duration_seconds)


class InMemoryWatchProgressRepository:
    def __init__(self) -> None:
        self._progress: dict[UUID, WatchProgress] = {}

    def get(self, video_id: UUID) -> WatchProgress | None:
        return self._progress.get(video_id)

    def get_many(self, video_ids: Iterable[UUID]) -> dict[UUID, WatchProgress]:
        return {i: self._progress[i] for i in video_ids if i in self._progress}

    def save(self, progress: WatchProgress) -> None:
        self._progress[progress.video_id] = progress

    def list_in_progress(self) -> list[WatchProgress]:
        started = (p for p in self._progress.values() if p.position_seconds > 0 and not p.completed)
        return sorted(started, key=lambda p: p.updated_at, reverse=True)


class InMemoryNoteRepository:
    def __init__(self) -> None:
        self._notes: dict[UUID, Note] = {}

    def get(self, note_id: UUID) -> Note | None:
        return self._notes.get(note_id)

    def add(self, note: Note) -> None:
        self._notes[note.id] = note

    def update(self, note: Note) -> None:
        self._notes[note.id] = note

    def delete(self, note_id: UUID) -> None:
        self._notes.pop(note_id, None)

    def list_for_video(self, video_id: UUID) -> list[Note]:
        return sort_notes(n for n in self._notes.values() if n.video_id == video_id)
