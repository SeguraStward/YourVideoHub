"""Errors as RFC 9457 Problem Details (``application/problem+json``).

Every problem carries a stable machine-readable ``code`` the frontend can switch on.
"""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.errors import (
    DomainError,
    DuplicateVideoError,
    ExternalServiceError,
    InvalidNoteError,
    InvalidProgressError,
    InvalidUrlError,
    NoteNotFoundError,
    UnsupportedProviderError,
    VideoNotFoundError,
    VideoUnavailableError,
)

PROBLEM_JSON = "application/problem+json"
logger = logging.getLogger(__name__)

# Domain error -> (HTTP status, code). Order matters only for subclasses.
_DOMAIN_ERRORS: list[tuple[type[DomainError], int, str]] = [
    (InvalidUrlError, 422, "invalid_url"),
    (UnsupportedProviderError, 422, "unsupported_provider"),
    (VideoUnavailableError, 422, "video_unavailable"),
    (DuplicateVideoError, 409, "duplicate_video"),
    (ExternalServiceError, 502, "provider_unreachable"),
    (VideoNotFoundError, 404, "video_not_found"),
    (InvalidProgressError, 422, "invalid_progress"),
    (NoteNotFoundError, 404, "note_not_found"),
    (InvalidNoteError, 422, "invalid_note"),
]


def problem(
    status: int, detail: str | None = None, code: str | None = None, **extensions: Any
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
    }
    if detail:
        body["detail"] = detail
    if code:
        body["code"] = code
    body.update(extensions)
    return JSONResponse(body, status_code=status, media_type=PROBLEM_JSON)


def install_problem_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail = None if exc.detail == HTTPStatus(exc.status_code).phrase else str(exc.detail)
        return problem(exc.status_code, detail)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return problem(422, "The request is not valid.", "validation_error", errors=errors)

    @app.exception_handler(DomainError)
    async def domain_handler(_request: Request, exc: DomainError) -> JSONResponse:
        for error_type, status, code in _DOMAIN_ERRORS:
            if isinstance(exc, error_type):
                extensions: dict[str, Any] = {}
                if isinstance(exc, DuplicateVideoError):
                    extensions["existing_id"] = str(exc.existing_id)
                return problem(status, str(exc), code, **extensions)
        return problem(500, "Unexpected error.", "internal_error")

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        logger.error("Unhandled error", exc_info=exc, extra={"request_id": request_id})
        return problem(
            500,
            "Something went wrong on our side. Mention this request id if you report it.",
            "internal_error",
            request_id=request_id,
        )
