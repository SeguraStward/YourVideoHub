"""One behaviour, two implementations.

Every VideoRepository (the in-memory fake used by unit tests and the real SQLite one)
must pass these tests. If the fake ever drifts from the real thing, this file fails,
so unit tests that rely on the fake stay trustworthy (Liskov substitution).
"""

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.adapters.persistence.database import create_db_engine, migrate
from app.adapters.persistence.video_repository import SqlVideoRepository
from app.application.ports import VideoRepository
from app.domain.errors import DuplicateVideoError
from app.domain.video import Video, VideoMetadata
from app.domain.video_url import Provider, parse_video_url
from tests.fakes import InMemoryVideoRepository

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def make_video(video_id: str = "dQw4w9WgXcQ", created_at: datetime = NOW) -> Video:
    return Video.create(
        uuid4(),
        parse_video_url(f"https://youtu.be/{video_id}"),
        VideoMetadata(title=f"Title {video_id}", channel="Channel", thumbnail_url=None),
        created_at,
    )


@pytest.fixture(params=["in_memory", "sqlite"])
def repo(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[VideoRepository]:
    if request.param == "in_memory":
        yield InMemoryVideoRepository()
        return
    engine = create_db_engine(tmp_path / "contract.db")
    migrate(engine)
    with Session(engine) as session, session.begin():
        yield SqlVideoRepository(session)
    engine.dispose()


def test_returns_what_was_added(repo: VideoRepository) -> None:
    video = make_video()
    repo.add(video)

    assert repo.get_by_ref(Provider.YOUTUBE, "dQw4w9WgXcQ") == video


def test_returns_none_for_an_unknown_video(repo: VideoRepository) -> None:
    assert repo.get_by_ref(Provider.YOUTUBE, "aaaaaaaaaaa") is None


def test_empty_repository_lists_nothing(repo: VideoRepository) -> None:
    assert repo.list_recent() == []


def test_us1_duplicate_raises_with_the_existing_id(repo: VideoRepository) -> None:
    first = make_video()
    repo.add(first)

    with pytest.raises(DuplicateVideoError) as error:
        repo.add(make_video())

    assert error.value.existing_id == first.id


def test_still_works_after_a_rejected_duplicate(repo: VideoRepository) -> None:
    first = make_video("aaaaaaaaaaa")
    repo.add(first)
    with pytest.raises(DuplicateVideoError):
        repo.add(make_video("aaaaaaaaaaa"))

    second = make_video("bbbbbbbbbbb", NOW + timedelta(seconds=1))
    repo.add(second)

    assert repo.list_recent() == [second, first]


def test_us2_lists_most_recent_first(repo: VideoRepository) -> None:
    older = make_video("aaaaaaaaaaa", NOW)
    newer = make_video("bbbbbbbbbbb", NOW + timedelta(seconds=1))
    repo.add(older)
    repo.add(newer)

    assert repo.list_recent() == [newer, older]


def test_gets_a_video_by_id(repo: VideoRepository) -> None:
    video = make_video()
    repo.add(video)

    assert repo.get(video.id) == video


def test_get_returns_none_for_an_unknown_id(repo: VideoRepository) -> None:
    assert repo.get(uuid4()) is None


def test_stores_the_duration_learned_from_the_player(repo: VideoRepository) -> None:
    video = make_video()
    repo.add(video)

    repo.set_duration(video.id, 212.5)

    assert repo.get(video.id) == replace(video, duration_seconds=212.5)
