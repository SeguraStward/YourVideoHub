"""Domain errors. The API layer maps each one to an HTTP status."""

from uuid import UUID


class DomainError(Exception):
    """Base class for every rule the domain enforces."""


class InvalidUrlError(DomainError):
    """The text is not an http(s) link to a single video."""


class UnsupportedProviderError(DomainError):
    """The link is valid but its site cannot be embedded (only YouTube in v1)."""


class DuplicateVideoError(DomainError):
    """The same video is already in the library."""

    def __init__(self, existing_id: UUID) -> None:
        super().__init__("This video is already in your library.")
        self.existing_id = existing_id


class VideoUnavailableError(DomainError):
    """The provider says the video does not exist, is private, or cannot be embedded."""


class ExternalServiceError(DomainError):
    """A provider could not be reached or answered unexpectedly."""


class InvalidProgressError(DomainError):
    """A saved position or duration is not a usable number."""


class VideoNotFoundError(DomainError):
    """No video in the library has this id."""


class InvalidNoteError(DomainError):
    """A note's body or timestamp breaks the rules (US-5)."""


class NoteNotFoundError(DomainError):
    """No note has this id."""
