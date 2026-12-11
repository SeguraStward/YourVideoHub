"""Contract for WatchProgressRepository: the fake and SQLite must behave the same (US-4)."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy.orm import Session

from app.adapters.persistence.database import create_db_engine, migrate
from app.adapters.persistence.video_repository import SqlVideoRepository
from app.adapters.persistence.watch_progress_repository import SqlWatchProgressRepository
from app.application.ports import VideoRepository, WatchProgressRepository
from app.domain.video import Video, VideoMetadata
from app.domain.video_url import parse_video_url
from app.domain.watch_progress import WatchProgress
from tests.fakes import InMemoryVideoRepository, InMemoryWatchProgressRepository

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


@dataclass
class Repos:
    videos: VideoRepository
    progress: WatchProgressRepository

    def add_video(self, external_id: str = "dQw4w9WgXcQ") -> UUID:
        video = Video.create(
            uuid4(),
            parse_video_url(f"https://youtu.be/{external_id}"),
            VideoMetadata(title="Title", channel="Channel", thumbnail_url=None),
            NOW,
        )
        self.videos.add(video)
        return video.id


@pytest.fixture(params=["in_memory", "sqlite"])
def repos(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Repos]:
    if request.param == "in_memory":
        yield Repos(InMemoryVideoRepository(), InMemoryWatchProgressRepository())
        return
    engine = create_db_engine(tmp_path / "contract.db")
    migrate(engine)
    with Session(engine) as session, session.begin():
        yield Repos(SqlVideoRepository(session), SqlWatchProgressRepository(session))
    engine.dispose()


def at(video_id: UUID, position: float, minutes_later: int = 0) -> WatchProgress:
    return WatchProgress.record(video_id, position, 600, NOW + timedelta(minutes=minutes_later))


def test_returns_none_before_anything_is_saved(repos: Repos) -> None:
    assert repos.progress.get(repos.add_video()) is None


def test_returns_what_was_saved(repos: Repos) -> None:
    progress = at(repos.add_video(), 42.5)
    repos.progress.save(progress)

    assert repos.progress.get(progress.video_id) == progress


def test_saving_again_replaces_the_previous_position(repos: Repos) -> None:
    video_id = repos.add_video()
    repos.progress.save(at(video_id, 10))
    latest = at(video_id, 590, minutes_later=1)

    repos.progress.save(latest)

    assert repos.progress.get(video_id) == latest


def test_gets_many_at_once_skipping_videos_without_progress(repos: Repos) -> None:
    started = repos.add_video("aaaaaaaaaaa")
    untouched = repos.add_video("bbbbbbbbbbb")
    repos.progress.save(at(started, 30))

    assert repos.progress.get_many([started, untouched]) == {started: at(started, 30)}


def test_continue_watching_is_started_and_unfinished_most_recent_first(repos: Repos) -> None:
    older = repos.add_video("aaaaaaaaaaa")
    newer = repos.add_video("bbbbbbbbbbb")
    finished = repos.add_video("ccccccccccc")
    at_zero = repos.add_video("ddddddddddd")
    repos.progress.save(at(older, 30, minutes_later=1))
    repos.progress.save(at(newer, 60, minutes_later=2))
    repos.progress.save(at(finished, 590, minutes_later=3))
    repos.progress.save(at(at_zero, 0, minutes_later=4))

    assert [p.video_id for p in repos.progress.list_in_progress()] == [newer, older]
