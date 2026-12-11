"""VideoRepository backed by SQLAlchemy (implements app.application.ports.VideoRepository)."""

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapters.persistence.models import VideoRow
from app.domain.errors import DuplicateVideoError
from app.domain.video import Video
from app.domain.video_url import Provider


class SqlVideoRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, video_id: UUID) -> Video | None:
        row = self._session.get(VideoRow, video_id)
        return None if row is None else _to_entity(row)

    def get_by_ref(self, provider: Provider, external_id: str) -> Video | None:
        row = self._session.scalar(
            select(VideoRow).where(
                VideoRow.provider == provider.value, VideoRow.external_id == external_id
            )
        )
        return None if row is None else _to_entity(row)

    def add(self, video: Video) -> None:
        try:
            with self._session.begin_nested():  # savepoint: a duplicate rolls back only this
                self._session.add(_to_row(video))
        except IntegrityError:
            existing = self.get_by_ref(video.provider, video.external_id)
            if existing is None:
                raise
            raise DuplicateVideoError(existing.id) from None

    def list_recent(self) -> list[Video]:
        rows = self._session.scalars(select(VideoRow).order_by(VideoRow.created_at.desc()))
        return [_to_entity(row) for row in rows]

    def set_duration(self, video_id: UUID, duration_seconds: float) -> None:
        self._session.execute(
            update(VideoRow)
            .where(VideoRow.id == video_id)
            .values(duration_seconds=duration_seconds)
        )


def _to_row(video: Video) -> VideoRow:
    return VideoRow(
        id=video.id,
        provider=video.provider.value,
        external_id=video.external_id,
        source_url=video.source_url,
        title=video.title,
        channel=video.channel,
        thumbnail_url=video.thumbnail_url,
        duration_seconds=video.duration_seconds,
        created_at=video.created_at,
    )


def _to_entity(row: VideoRow) -> Video:
    return Video(
        id=row.id,
        provider=Provider(row.provider),
        external_id=row.external_id,
        source_url=row.source_url,
        title=row.title,
        channel=row.channel,
        thumbnail_url=row.thumbnail_url,
        duration_seconds=row.duration_seconds,
        created_at=row.created_at,
    )
