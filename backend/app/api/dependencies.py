"""What the web layer needs, expressed as interfaces it owns (dependency inversion).

The composition root (app.container) provides the implementation and stores it in
``app.state.services``. This module never imports adapters or SQLAlchemy.
"""

from collections.abc import Iterator
from contextlib import AbstractContextManager
from typing import Annotated, Protocol, cast

from fastapi import Depends, Request

from app.application.notes import AddNote, DeleteNote, EditNote, ListNotes
from app.application.videos import AddVideo, GetVideo, ListVideos, SaveProgress


class UseCases(Protocol):
    """Use cases bound to one transaction: committed on success, rolled back on error."""

    @property
    def add_video(self) -> AddVideo: ...

    @property
    def list_videos(self) -> ListVideos: ...

    @property
    def get_video(self) -> GetVideo: ...

    @property
    def save_progress(self) -> SaveProgress: ...

    @property
    def add_note(self) -> AddNote: ...

    @property
    def list_notes(self) -> ListNotes: ...

    @property
    def edit_note(self) -> EditNote: ...

    @property
    def delete_note(self) -> DeleteNote: ...


class Services(Protocol):
    def transaction(self) -> AbstractContextManager[UseCases]: ...

    def database_ok(self) -> bool: ...


def get_services(request: Request) -> Services:
    return cast(Services, request.app.state.services)


ServicesDep = Annotated[Services, Depends(get_services)]


def get_use_cases(services: ServicesDep) -> Iterator[UseCases]:
    with services.transaction() as use_cases:
        yield use_cases


UseCasesDep = Annotated[UseCases, Depends(get_use_cases)]
