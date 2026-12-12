"""Timestamped notes (US-5)."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Response, status
from pydantic import BaseModel, Field

from app.api.dependencies import UseCasesDep
from app.application.notes import KEEP
from app.domain.errors import InvalidNoteError
from app.domain.note import Note

router = APIRouter(tags=["notes"])

# NaN/Infinity are valid JSON numbers for many parsers but never a position in a video.
Timestamp = Field(default=None, ge=0, allow_inf_nan=False, examples=[42.5])


class AddNoteRequest(BaseModel):
    body: str = Field(examples=["The key idea is at this point."])
    timestamp_seconds: float | None = Timestamp


class EditNoteRequest(BaseModel):
    """Only the fields that are sent change. `"timestamp_seconds": null` clears it."""

    body: str | None = Field(default=None, min_length=1)
    timestamp_seconds: float | None = Timestamp


class NoteResponse(BaseModel):
    id: UUID
    video_id: UUID
    body: str
    timestamp_seconds: float | None = Field(description="Null for a general note.")
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, note: Note) -> "NoteResponse":
        return cls(
            id=note.id,
            video_id=note.video_id,
            body=note.body,
            timestamp_seconds=note.timestamp_seconds,
            created_at=note.created_at,
            updated_at=note.updated_at,
        )


class NoteList(BaseModel):
    items: list[NoteResponse] = Field(
        description="General notes first, then by timestamp; ties in the order written."
    )


@router.get("/videos/{video_id}/notes")
def list_notes(video_id: UUID, use_cases: UseCasesDep) -> NoteList:
    return NoteList(items=[NoteResponse.from_entity(n) for n in use_cases.list_notes(video_id)])


@router.post("/videos/{video_id}/notes", status_code=status.HTTP_201_CREATED)
def add_note(video_id: UUID, body: AddNoteRequest, use_cases: UseCasesDep) -> NoteResponse:
    note = use_cases.add_note(video_id, body.body, body.timestamp_seconds)
    return NoteResponse.from_entity(note)


@router.patch("/notes/{note_id}")
def edit_note(note_id: UUID, body: EditNoteRequest, use_cases: UseCasesDep) -> NoteResponse:
    sent = body.model_fields_set
    if "body" in sent and body.body is None:
        # `null` means "clear" for the timestamp, but a note cannot lose its text.
        raise InvalidNoteError("A note cannot be empty.")
    note = use_cases.edit_note(
        note_id,
        body=body.body,
        timestamp_seconds=body.timestamp_seconds if "timestamp_seconds" in sent else KEEP,
    )
    return NoteResponse.from_entity(note)


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: UUID, use_cases: UseCasesDep) -> Response:
    use_cases.delete_note(note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
