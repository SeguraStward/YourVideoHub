"""Watch progress (glossary: Watch progress, Completed). US-4."""

import math
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.errors import InvalidProgressError

COMPLETED_RATIO = 0.95
"""At or past this share of the duration, a video counts as completed."""

RESTART_WITHIN_SECONDS = 5.0
"""Resuming this close to the end restarts the video instead."""


@dataclass(frozen=True, slots=True)
class WatchProgress:
    video_id: UUID
    position_seconds: float
    duration_seconds: float
    completed: bool
    updated_at: datetime

    @classmethod
    def record(
        cls, video_id: UUID, position_seconds: float, duration_seconds: float, now: datetime
    ) -> "WatchProgress":
        """Build the progress the player just reported, enforcing the US-4 rules.

        The position is clamped into the video, because players report slightly
        negative or past-the-end values around seeks and the end of playback.
        Completion follows the latest save, so replaying a video un-completes it.
        """
        if not math.isfinite(duration_seconds) or duration_seconds <= 0:
            raise InvalidProgressError("The duration must be a positive number of seconds.")
        if not math.isfinite(position_seconds):
            raise InvalidProgressError("The position must be a number of seconds.")
        position = min(max(position_seconds, 0.0), duration_seconds)
        return cls(
            video_id=video_id,
            position_seconds=position,
            duration_seconds=duration_seconds,
            completed=position >= COMPLETED_RATIO * duration_seconds,
            updated_at=now,
        )

    @property
    def resume_position(self) -> float:
        """Where playback should start next time."""
        near_the_end = self.duration_seconds - self.position_seconds <= RESTART_WITHIN_SECONDS
        return 0.0 if self.completed or near_the_end else self.position_seconds
