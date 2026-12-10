"""FastAPI dependencies: one database transaction per request, use cases wired to adapters."""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.adapters.persistence.video_repository import SqlVideoRepository
from app.application.ports import MetadataFetcher
from app.application.videos import AddVideo, ListVideos


def get_session(request: Request) -> Iterator[Session]:
    """Commit when the request succeeds, roll back when it raises."""
    with Session(request.app.state.engine) as session, session.begin():
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def utc_now() -> datetime:
    return datetime.now(UTC)


def get_add_video(request: Request, session: SessionDep) -> AddVideo:
    fetcher: MetadataFetcher = request.app.state.metadata_fetcher
    return AddVideo(SqlVideoRepository(session), fetcher, clock=utc_now)


def get_list_videos(session: SessionDep) -> ListVideos:
    return ListVideos(SqlVideoRepository(session))
