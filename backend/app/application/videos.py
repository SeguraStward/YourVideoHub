"""Use cases for the library (US-1, US-2)."""

from collections.abc import Callable
from datetime import datetime
from uuid import UUID, uuid4

from app.application.ports import MetadataFetcher, VideoRepository
from app.domain.errors import DuplicateVideoError
from app.domain.video import Video
from app.domain.video_url import parse_video_url

Clock = Callable[[], datetime]


class AddVideo:
    def __init__(
        self,
        repository: VideoRepository,
        metadata: MetadataFetcher,
        clock: Clock,
        new_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._repository = repository
        self._metadata = metadata
        self._clock = clock
        self._new_id = new_id

    def __call__(self, url: str) -> Video:
        ref = parse_video_url(url)
        existing = self._repository.get_by_ref(ref.provider, ref.external_id)
        if existing is not None:
            raise DuplicateVideoError(existing.id)
        video = Video.create(self._new_id(), ref, self._metadata.fetch(ref), self._clock())
        self._repository.add(video)
        return video


class ListVideos:
    def __init__(self, repository: VideoRepository) -> None:
        self._repository = repository

    def __call__(self) -> list[Video]:
        return self._repository.list_recent()
