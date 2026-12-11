"""Composition root: the only place that knows which adapters implement which ports."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.adapters.persistence.note_repository import SqlNoteRepository
from app.adapters.persistence.video_repository import SqlVideoRepository
from app.adapters.persistence.watch_progress_repository import SqlWatchProgressRepository
from app.application.notes import AddNote, DeleteNote, EditNote, ListNotes
from app.application.ports import MetadataFetcher
from app.application.videos import AddVideo, Clock, GetVideo, ListVideos, SaveProgress


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class SqlUseCases:
    add_video: AddVideo
    list_videos: ListVideos
    get_video: GetVideo
    save_progress: SaveProgress
    add_note: AddNote
    list_notes: ListNotes
    edit_note: EditNote
    delete_note: DeleteNote


@dataclass(frozen=True, slots=True)
class Container:
    """Implements app.api.dependencies.Services."""

    engine: Engine
    metadata_fetcher: MetadataFetcher
    clock: Clock = utc_now

    @contextmanager
    def transaction(self) -> Iterator[SqlUseCases]:
        with Session(self.engine) as session, session.begin():
            videos = SqlVideoRepository(session)
            progress = SqlWatchProgressRepository(session)
            notes = SqlNoteRepository(session)
            yield SqlUseCases(
                add_video=AddVideo(videos, self.metadata_fetcher, clock=self.clock),
                list_videos=ListVideos(videos, progress),
                get_video=GetVideo(videos, progress),
                save_progress=SaveProgress(videos, progress, clock=self.clock),
                add_note=AddNote(videos, notes, clock=self.clock),
                list_notes=ListNotes(videos, notes),
                edit_note=EditNote(notes, clock=self.clock),
                delete_note=DeleteNote(notes),
            )

    def database_ok(self) -> bool:
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True
