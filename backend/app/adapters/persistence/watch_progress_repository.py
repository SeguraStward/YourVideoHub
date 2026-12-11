"""WatchProgressRepository backed by SQLAlchemy (implements the port in app.application.ports)."""

from collections.abc import Iterable
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.adapters.persistence.models import WatchProgressRow
from app.domain.watch_progress import WatchProgress


class SqlWatchProgressRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, video_id: UUID) -> WatchProgress | None:
        row = self._session.get(WatchProgressRow, video_id)
        return None if row is None else _to_entity(row)

    def get_many(self, video_ids: Iterable[UUID]) -> dict[UUID, WatchProgress]:
        rows = self._session.scalars(
            select(WatchProgressRow).where(WatchProgressRow.video_id.in_(list(video_ids)))
        )
        return {row.video_id: _to_entity(row) for row in rows}

    def save(self, progress: WatchProgress) -> None:
        # One atomic upsert: no read-then-write race between two open tabs.
        values = {
            "video_id": progress.video_id,
            "position_seconds": progress.position_seconds,
            "duration_seconds": progress.duration_seconds,
            "completed": progress.completed,
            "updated_at": progress.updated_at,
        }
        statement = insert(WatchProgressRow).values(values)
        self._session.execute(
            statement.on_conflict_do_update(
                index_elements=[WatchProgressRow.video_id],
                set_={k: statement.excluded[k] for k in values if k != "video_id"},
            ),
            execution_options={"synchronize_session": False},
        )
        self._session.expire_all()  # the identity map may hold the old row

    def list_in_progress(self) -> list[WatchProgress]:
        rows = self._session.scalars(
            select(WatchProgressRow)
            .where(WatchProgressRow.position_seconds > 0, WatchProgressRow.completed.is_(False))
            .order_by(WatchProgressRow.updated_at.desc())
        )
        return [_to_entity(row) for row in rows]


def _to_entity(row: WatchProgressRow) -> WatchProgress:
    return WatchProgress(
        video_id=row.video_id,
        position_seconds=row.position_seconds,
        duration_seconds=row.duration_seconds,
        completed=row.completed,
        updated_at=row.updated_at,
    )
