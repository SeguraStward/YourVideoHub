"""US-4: resume where I left off. Pure rules, no I/O."""

import math
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.domain.errors import InvalidProgressError
from app.domain.watch_progress import WatchProgress

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
VIDEO_ID = uuid4()


def record(position: float, duration: float) -> WatchProgress:
    return WatchProgress.record(VIDEO_ID, position, duration, NOW)


class TestRecord:
    def test_keeps_position_duration_and_time(self) -> None:
        progress = record(42.5, 600)

        assert progress.video_id == VIDEO_ID
        assert progress.position_seconds == 42.5
        assert progress.duration_seconds == 600
        assert progress.updated_at == NOW

    @pytest.mark.parametrize(
        ("position", "expected"),
        [(-3, 0), (605, 600)],
        ids=["negative becomes 0", "past the end becomes the duration"],
    )
    def test_clamps_position_into_the_video(self, position: float, expected: float) -> None:
        assert record(position, 600).position_seconds == expected

    @pytest.mark.parametrize("duration", [0, -1, math.nan, math.inf])
    def test_rejects_a_duration_that_is_not_positive_and_finite(self, duration: float) -> None:
        with pytest.raises(InvalidProgressError):
            record(10, duration)

    @pytest.mark.parametrize("position", [math.nan, math.inf, -math.inf])
    def test_rejects_a_position_that_is_not_finite(self, position: float) -> None:
        with pytest.raises(InvalidProgressError):
            record(position, 600)


class TestCompleted:
    """US-4: at >= 95 % the video is marked completed."""

    @pytest.mark.parametrize(
        ("position", "completed"),
        [(0, False), (569.9, False), (570, True), (600, True)],
    )
    def test_completed_from_95_percent(self, position: float, completed: bool) -> None:
        assert record(position, 600).completed is completed

    def test_rewatching_from_the_start_is_no_longer_completed(self) -> None:
        # Completion reflects the latest save, so a replay shows up in Continue watching.
        assert record(30, 600).completed is False


class TestResumePosition:
    """US-4: resume at the saved position, unless the video is (almost) over."""

    def test_resumes_where_you_left_off(self) -> None:
        assert record(120, 600).resume_position == 120

    # The 5 s rule only matters for videos under 100 s; on longer ones 95 % comes first.
    def test_restarts_when_within_the_last_5_seconds(self) -> None:
        progress = record(56, 60)  # 4 s left, but only 93 % watched

        assert progress.completed is False
        assert progress.resume_position == 0

    def test_resumes_just_before_the_last_5_seconds(self) -> None:
        assert record(54.9, 60).resume_position == 54.9

    def test_restarts_when_completed(self) -> None:
        # 10 s left on a 200 s video: not in the last 5 s, but >= 95 %.
        assert record(190, 200).resume_position == 0
