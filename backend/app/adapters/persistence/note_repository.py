"""NoteRepository backed by SQLAlchemy (implements the port in app.application.ports)."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.adapters.persistence.models import NoteRow
from app.domain.note import Note


class SqlNoteRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, note_id: UUID) -> Note | None:
        row = self._session.get(NoteRow, note_id)
        return None if row is None else _to_entity(row)

    def add(self, note: Note) -> None:
        self._session.add(_to_row(note))
        self._session.flush()

    def update(self, note: Note) -> None:
        self._session.merge(_to_row(note))
        self._session.flush()

    def delete(self, note_id: UUID) -> None:
        self._session.execute(delete(NoteRow).where(NoteRow.id == note_id))
        self._session.expire_all()

    def list_for_video(self, video_id: UUID) -> list[Note]:
        rows = self._session.scalars(
            select(NoteRow)
            .where(NoteRow.video_id == video_id)
            .order_by(
                NoteRow.timestamp_seconds.is_not(None),  # general notes (NULL) first
                NoteRow.timestamp_seconds,
                NoteRow.created_at,
            )
        )
        return [_to_entity(row) for row in rows]


def _to_row(note: Note) -> NoteRow:
    return NoteRow(
        id=note.id,
        video_id=note.video_id,
        body=note.body,
        timestamp_seconds=note.timestamp_seconds,
        created_at=note.created_at,
        updated_at=note.updated_at,
    )


def _to_entity(row: NoteRow) -> Note:
    return Note(
        id=row.id,
        video_id=row.video_id,
        body=row.body,
        timestamp_seconds=row.timestamp_seconds,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
