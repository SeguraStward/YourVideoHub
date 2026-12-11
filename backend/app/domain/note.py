"""Notes (glossary: Note, Timestamp). US-5."""

import math
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from app.domain.errors import InvalidNoteError

NOTE_BODY_MAX = 10_000
"""Characters, after trimming surrounding whitespace."""


def _clean_body(body: str) -> str:
    cleaned = body.strip()
    if not cleaned:
        raise InvalidNoteError("A note cannot be empty.")
    if len(cleaned) > NOTE_BODY_MAX:
        raise InvalidNoteError(f"A note can have at most {NOTE_BODY_MAX:,} characters.")
    return cleaned


def _check_timestamp(timestamp: float | None) -> float | None:
    if timestamp is not None and (not math.isfinite(timestamp) or timestamp < 0):
        raise InvalidNoteError("A timestamp must be a position in the video, in seconds.")
    return timestamp


@dataclass(frozen=True, slots=True)
class Note:
    id: UUID
    video_id: UUID
    body: str
    timestamp_seconds: float | None
    """None for a general note."""
    created_at: datetime
    updated_at: datetime

    @classmethod
    def create(
        cls,
        id: UUID,
        video_id: UUID,
        body: str,
        timestamp_seconds: float | None,
        now: datetime,
    ) -> "Note":
        return cls(
            id=id,
            video_id=video_id,
            body=_clean_body(body),
            timestamp_seconds=_check_timestamp(timestamp_seconds),
            created_at=now,
            updated_at=now,
        )

    def edit(self, body: str, timestamp_seconds: float | None, now: datetime) -> "Note":
        return replace(
            self,
            body=_clean_body(body),
            timestamp_seconds=_check_timestamp(timestamp_seconds),
            updated_at=now,
        )


def note_order(note: Note) -> tuple[bool, float, datetime]:
    """US-5: general notes first, then by timestamp; ties in the order they were written."""
    return (note.timestamp_seconds is not None, note.timestamp_seconds or 0.0, note.created_at)


def sort_notes(notes: Iterable[Note]) -> list[Note]:
    return sorted(notes, key=note_order)
