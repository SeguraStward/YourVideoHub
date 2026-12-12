"""Use cases for timestamped notes (US-5)."""

from collections.abc import Callable
from enum import Enum
from typing import Final, Literal
from uuid import UUID, uuid4

from app.application.ports import NoteRepository, VideoRepository
from app.application.videos import Clock
from app.domain.errors import NoteNotFoundError, VideoNotFoundError
from app.domain.note import Note


class _Keep(Enum):
    KEEP = "keep"


KEEP: Final = _Keep.KEEP
"""Leave the timestamp as it is (``None`` would clear it, making a general note)."""

Keep = Literal[_Keep.KEEP]


class AddNote:
    def __init__(
        self,
        videos: VideoRepository,
        notes: NoteRepository,
        clock: Clock,
        new_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._videos = videos
        self._notes = notes
        self._clock = clock
        self._new_id = new_id

    def __call__(self, video_id: UUID, body: str, timestamp_seconds: float | None) -> Note:
        if self._videos.get(video_id) is None:
            raise VideoNotFoundError("This video is not in your library.")
        note = Note.create(self._new_id(), video_id, body, timestamp_seconds, self._clock())
        self._notes.add(note)
        return note


class ListNotes:
    def __init__(self, videos: VideoRepository, notes: NoteRepository) -> None:
        self._videos = videos
        self._notes = notes

    def __call__(self, video_id: UUID) -> list[Note]:
        if self._videos.get(video_id) is None:
            raise VideoNotFoundError("This video is not in your library.")
        return self._notes.list_for_video(video_id)


class EditNote:
    def __init__(self, notes: NoteRepository, clock: Clock) -> None:
        self._notes = notes
        self._clock = clock

    def __call__(
        self,
        note_id: UUID,
        *,
        body: str | None = None,
        timestamp_seconds: float | Keep | None = KEEP,
    ) -> Note:
        note = self._notes.get(note_id)
        if note is None:
            raise NoteNotFoundError("This note does not exist.")
        edited = note.edit(
            note.body if body is None else body,
            note.timestamp_seconds if timestamp_seconds is KEEP else timestamp_seconds,
            self._clock(),
        )
        self._notes.update(edited)
        return edited


class DeleteNote:
    def __init__(self, notes: NoteRepository) -> None:
        self._notes = notes

    def __call__(self, note_id: UUID) -> None:
        if self._notes.get(note_id) is None:
            raise NoteNotFoundError("This note does not exist.")
        self._notes.delete(note_id)
