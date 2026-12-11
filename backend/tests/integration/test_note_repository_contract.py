"""Contract for NoteRepository: the fake and SQLite must behave the same (US-5)."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy.orm import Session

from app.adapters.persistence.database import create_db_engine, migrate
from app.adapters.persistence.note_repository import SqlNoteRepository
from app.adapters.persistence.video_repository import SqlVideoRepository
from app.application.ports import NoteRepository, VideoRepository
from app.domain.note import Note
from app.domain.video import Video, VideoMetadata
from app.domain.video_url import parse_video_url
from tests.fakes import InMemoryNoteRepository, InMemoryVideoRepository

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


@dataclass
class Repos:
    videos: VideoRepository
    notes: NoteRepository

    def add_video(self, external_id: str = "dQw4w9WgXcQ") -> UUID:
        video = Video.create(
            uuid4(),
            parse_video_url(f"https://youtu.be/{external_id}"),
            VideoMetadata(title="Title", channel="Channel", thumbnail_url=None),
            NOW,
        )
        self.videos.add(video)
        return video.id

    def add_note(
        self, video_id: UUID, body: str, timestamp: float | None, seconds_later: int = 0
    ) -> Note:
        note = Note.create(
            uuid4(), video_id, body, timestamp, NOW + timedelta(seconds=seconds_later)
        )
        self.notes.add(note)
        return note


@pytest.fixture(params=["in_memory", "sqlite"])
def repos(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Repos]:
    if request.param == "in_memory":
        yield Repos(InMemoryVideoRepository(), InMemoryNoteRepository())
        return
    engine = create_db_engine(tmp_path / "contract.db")
    migrate(engine)
    with Session(engine) as session, session.begin():
        yield Repos(SqlVideoRepository(session), SqlNoteRepository(session))
    engine.dispose()


def test_returns_what_was_added(repos: Repos) -> None:
    note = repos.add_note(repos.add_video(), "Key idea", 42.5)

    assert repos.notes.get(note.id) == note


def test_returns_none_for_an_unknown_note(repos: Repos) -> None:
    assert repos.notes.get(uuid4()) is None


def test_a_video_without_notes_lists_nothing(repos: Repos) -> None:
    assert repos.notes.list_for_video(repos.add_video()) == []


def test_us5_lists_general_notes_first_then_by_timestamp(repos: Repos) -> None:
    video_id = repos.add_video()
    late = repos.add_note(video_id, "late", 300)
    general_new = repos.add_note(video_id, "general new", None, seconds_later=2)
    early = repos.add_note(video_id, "early", 5)
    general_old = repos.add_note(video_id, "general old", None, seconds_later=1)
    tie = repos.add_note(video_id, "same time as early, written later", 5, seconds_later=3)

    assert repos.notes.list_for_video(video_id) == [general_old, general_new, early, tie, late]


def test_lists_only_the_notes_of_that_video(repos: Repos) -> None:
    mine = repos.add_video("aaaaaaaaaaa")
    other = repos.add_video("bbbbbbbbbbb")
    note = repos.add_note(mine, "mine", 1)
    repos.add_note(other, "other", 1)

    assert repos.notes.list_for_video(mine) == [note]


def test_update_stores_the_edited_note(repos: Repos) -> None:
    note = repos.add_note(repos.add_video(), "Old", 10)
    edited = note.edit("New", None, NOW + timedelta(minutes=1))

    repos.notes.update(edited)

    assert repos.notes.get(note.id) == edited


def test_delete_removes_only_that_note(repos: Repos) -> None:
    video_id = repos.add_video()
    gone = repos.add_note(video_id, "gone", 1)
    kept = repos.add_note(video_id, "kept", 2)

    repos.notes.delete(gone.id)

    assert repos.notes.get(gone.id) is None
    assert repos.notes.list_for_video(video_id) == [kept]
