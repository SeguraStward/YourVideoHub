"""US-5: timestamped notes. Pure rules, no I/O."""

import math
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.domain.errors import InvalidNoteError
from app.domain.note import NOTE_BODY_MAX, Note, sort_notes

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
VIDEO_ID = uuid4()


def note(body: str = "Remember this", timestamp: float | None = 42.0, at: datetime = NOW) -> Note:
    return Note.create(uuid4(), VIDEO_ID, body, timestamp, at)


class TestCreate:
    def test_keeps_body_timestamp_and_times(self) -> None:
        created = note("Key idea", 42.5)

        assert created.video_id == VIDEO_ID
        assert created.body == "Key idea"
        assert created.timestamp_seconds == 42.5
        assert created.created_at == created.updated_at == NOW

    def test_us5_a_note_without_timestamp_is_a_general_note(self) -> None:
        assert note(timestamp=None).timestamp_seconds is None

    def test_trims_surrounding_whitespace_but_keeps_line_breaks_inside(self) -> None:
        assert note("  first line\nsecond line \n").body == "first line\nsecond line"

    @pytest.mark.parametrize("body", ["", "   ", "\n\t "], ids=["empty", "spaces", "blank lines"])
    def test_us5_rejects_an_empty_body(self, body: str) -> None:
        with pytest.raises(InvalidNoteError):
            note(body)

    def test_us5_accepts_exactly_10000_characters(self) -> None:
        assert len(note("x" * NOTE_BODY_MAX).body) == 10_000

    def test_us5_rejects_more_than_10000_characters(self) -> None:
        with pytest.raises(InvalidNoteError):
            note("x" * (NOTE_BODY_MAX + 1))

    @pytest.mark.parametrize("timestamp", [-0.1, math.nan, math.inf])
    def test_rejects_a_timestamp_that_is_negative_or_not_finite(self, timestamp: float) -> None:
        with pytest.raises(InvalidNoteError):
            note(timestamp=timestamp)


class TestEdit:
    def test_changes_body_and_timestamp_and_records_when(self) -> None:
        later = NOW + timedelta(minutes=5)

        edited = note("Old", 10).edit("New", 20, later)

        assert (edited.body, edited.timestamp_seconds) == ("New", 20)
        assert edited.created_at == NOW
        assert edited.updated_at == later

    def test_us5_clearing_the_timestamp_makes_it_a_general_note(self) -> None:
        assert note(timestamp=10).edit("Same", None, NOW).timestamp_seconds is None

    def test_applies_the_same_rules_as_create(self) -> None:
        with pytest.raises(InvalidNoteError):
            note().edit("  ", 10, NOW)


class TestOrder:
    def test_us5_general_notes_first_then_by_timestamp(self) -> None:
        late = note("late", 300)
        general = note("general", None)
        early = note("early", 5)

        assert [n.body for n in sort_notes([late, general, early])] == ["general", "early", "late"]

    def test_ties_keep_the_order_they_were_written(self) -> None:
        first = note("first", 60, NOW)
        second = note("second", 60, NOW + timedelta(seconds=1))
        general_old = note("general old", None, NOW)
        general_new = note("general new", None, NOW + timedelta(seconds=1))

        ordered = sort_notes([second, general_new, first, general_old])

        assert [n.body for n in ordered] == ["general old", "general new", "first", "second"]
