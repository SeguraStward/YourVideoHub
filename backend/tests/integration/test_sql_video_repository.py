"""SqlVideoRepository against a real SQLite file whose schema comes from the migrations."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.adapters.persistence.database import (
    check_models_match_migrations,
    create_db_engine,
    migrate,
)
from app.adapters.persistence.video_repository import SqlVideoRepository
from app.domain.errors import DuplicateVideoError
from app.domain.video import Video, VideoMetadata
from app.domain.video_url import Provider, parse_video_url

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def make_video(video_id: str = "dQw4w9WgXcQ", created_at: datetime = NOW) -> Video:
    return Video.create(
        uuid4(),
        parse_video_url(f"https://youtu.be/{video_id}"),
        VideoMetadata(title=f"Title {video_id}", channel="Channel", thumbnail_url=None),
        created_at,
    )


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    engine = create_db_engine(tmp_path / "test.db")
    migrate(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as session, session.begin():
        yield session


def test_models_match_migrations(engine: Engine) -> None:
    check_models_match_migrations(engine)


def test_sqlite_runs_in_wal_mode_with_foreign_keys(engine: Engine) -> None:
    with engine.connect() as conn:
        assert conn.execute(text("PRAGMA journal_mode")).scalar() == "wal"
        assert conn.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_migrate_is_idempotent(engine: Engine) -> None:
    migrate(engine)


def test_round_trips_a_video(engine: Engine) -> None:
    video = make_video()
    with Session(engine) as session, session.begin():
        SqlVideoRepository(session).add(video)

    with Session(engine) as session:
        loaded = SqlVideoRepository(session).get_by_ref(Provider.YOUTUBE, "dQw4w9WgXcQ")

    assert loaded == video
    assert loaded is not None and loaded.created_at.tzinfo is not None


def test_get_by_ref_returns_none_when_missing(session: Session) -> None:
    assert SqlVideoRepository(session).get_by_ref(Provider.YOUTUBE, "aaaaaaaaaaa") is None


def test_us1_adding_the_same_video_twice_raises_duplicate(session: Session) -> None:
    repo = SqlVideoRepository(session)
    first = make_video()
    repo.add(first)

    with pytest.raises(DuplicateVideoError) as error:
        repo.add(make_video())

    assert error.value.existing_id == first.id


def test_us2_lists_most_recent_first(session: Session) -> None:
    repo = SqlVideoRepository(session)
    older = make_video("aaaaaaaaaaa", NOW)
    newer = make_video("bbbbbbbbbbb", NOW + timedelta(seconds=1))
    repo.add(older)
    repo.add(newer)

    assert repo.list_recent() == [newer, older]


def test_migrations_downgrade_and_upgrade_cleanly(engine: Engine) -> None:
    from alembic import command

    from app.adapters.persistence.database import alembic_config

    with engine.begin() as connection:
        command.downgrade(alembic_config(connection), "base")
    with engine.connect() as connection:
        tables = connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        assert "videos" not in {row[0] for row in tables}

    migrate(engine)
    check_models_match_migrations(engine)


def test_naive_datetimes_are_rejected(session: Session) -> None:
    from sqlalchemy.exc import StatementError

    naive = make_video(created_at=datetime(2026, 12, 10, 12, 0))  # noqa: DTZ001

    with pytest.raises(StatementError, match="Naive datetimes"):
        SqlVideoRepository(session).add(naive)
