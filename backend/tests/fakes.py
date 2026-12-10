"""In-memory adapters for unit tests (ADR-0009: fakes over mocks)."""

from uuid import UUID

from app.domain.errors import DuplicateVideoError
from app.domain.video import Video
from app.domain.video_url import Provider


class InMemoryVideoRepository:
    def __init__(self) -> None:
        self._videos: dict[UUID, Video] = {}

    def get_by_ref(self, provider: Provider, external_id: str) -> Video | None:
        return next(
            (
                v
                for v in self._videos.values()
                if v.provider == provider and v.external_id == external_id
            ),
            None,
        )

    def add(self, video: Video) -> None:
        existing = self.get_by_ref(video.provider, video.external_id)
        if existing is not None:
            raise DuplicateVideoError(existing.id)
        self._videos[video.id] = video

    def list_recent(self) -> list[Video]:
        return sorted(self._videos.values(), key=lambda v: v.created_at, reverse=True)
