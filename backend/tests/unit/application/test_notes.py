"""US-5: timestamped notes, through the use cases with in-memory fakes."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.application.notes import KEEP, AddNote, DeleteNote, EditNote, ListNotes
from app.domain.errors import InvalidNoteError, NoteNotFoundError, VideoNotFoundError
from app.domain.note import Note
from app.domain.video import Video, VideoMetadata
from app.domain.video_url import parse_video_url
from tests.fakes import InMemoryNoteRepository, InMemoryVideoRepository

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
NOTE_ID = UUID("00000000-0000-4000-8000-000000000001")


class Notebook:
    def __init__(self) -> None:
        self.videos = InMemoryVideoRepository()
        self.notes = InMemoryNoteRepository()
        self.now = NOW
        clock = lambda: self.now  # noqa: E731
        self.add = AddNote(self.videos, self.notes, clock=clock, new_id=lambda: NOTE_ID)
        self.list = ListNotes(self.videos, self.notes)
        self.edit = EditNote(self.notes, clock=clock)
        self.delete = DeleteNote(self.notes)

    def video(self) -> UUID:
        video = Video.create(
            uuid4(),
            parse_video_url("https://youtu.be/dQw4w9WgXcQ"),
            VideoMetadata(title="Title", channel="Channel", thumbnail_url=None),
            NOW,
        )
        self.videos.add(video)
        return video.id


@pytest.fixture
def book() -> Notebook:
    return Notebook()


class TestAddNote:
    def test_us5_adds_a_note_at_a_position(self, book: Notebook) -> None:
        video_id = book.video()

        note = book.add(video_id, "Key idea", 42.5)

        assert note == Note(NOTE_ID, video_id, "Key idea", 42.5, NOW, NOW)
        assert book.notes.get(NOTE_ID) == note

    def test_us5_adds_a_general_note(self, book: Notebook) -> None:
        assert book.add(book.video(), "Overall: great", None).timestamp_seconds is None

    def test_unknown_video_raises_not_found(self, book: Notebook) -> None:
        with pytest.raises(VideoNotFoundError):
            book.add(uuid4(), "Key idea", 1)

    def test_invalid_note_is_not_stored(self, book: Notebook) -> None:
        with pytest.raises(InvalidNoteError):
            book.add(book.video(), "   ", 1)

        assert book.notes.get(NOTE_ID) is None


class TestListNotes:
    def test_us5_lists_in_order(self, book: Notebook) -> None:
        video_id = book.video()
        book.notes.add(Note.create(uuid4(), video_id, "late", 300, NOW))
        book.notes.add(Note.create(uuid4(), video_id, "general", None, NOW))

        assert [n.body for n in book.list(video_id)] == ["general", "late"]

    def test_unknown_video_raises_not_found(self, book: Notebook) -> None:
        with pytest.raises(VideoNotFoundError):
            book.list(uuid4())


class TestEditNote:
    @pytest.fixture
    def note(self, book: Notebook) -> Note:
        note = book.add(book.video(), "Old body", 10)
        book.now = NOW + timedelta(minutes=5)
        return note

    def test_us5_edits_only_the_body(self, book: Notebook, note: Note) -> None:
        edited = book.edit(note.id, body="New body")

        assert (edited.body, edited.timestamp_seconds) == ("New body", 10)
        assert edited.updated_at == book.now
        assert book.notes.get(note.id) == edited

    def test_us5_moves_only_the_timestamp(self, book: Notebook, note: Note) -> None:
        edited = book.edit(note.id, timestamp_seconds=20)

        assert (edited.body, edited.timestamp_seconds) == ("Old body", 20)

    def test_us5_clearing_the_timestamp_makes_a_general_note(
        self, book: Notebook, note: Note
    ) -> None:
        assert book.edit(note.id, timestamp_seconds=None).timestamp_seconds is None

    def test_keep_is_the_default_for_the_timestamp(self, book: Notebook, note: Note) -> None:
        assert book.edit(note.id, body="x", timestamp_seconds=KEEP).timestamp_seconds == 10

    def test_unknown_note_raises_not_found(self, book: Notebook) -> None:
        with pytest.raises(NoteNotFoundError):
            book.edit(uuid4(), body="x")

    def test_invalid_edit_leaves_the_note_unchanged(self, book: Notebook, note: Note) -> None:
        with pytest.raises(InvalidNoteError):
            book.edit(note.id, body="  ")

        assert book.notes.get(note.id) == note


class TestDeleteNote:
    def test_us5_deletes_a_note(self, book: Notebook) -> None:
        note = book.add(book.video(), "Bye", 1)

        book.delete(note.id)

        assert book.notes.get(note.id) is None

    def test_unknown_note_raises_not_found(self, book: Notebook) -> None:
        with pytest.raises(NoteNotFoundError):
            book.delete(uuid4())
