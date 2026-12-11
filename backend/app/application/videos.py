"""Use cases for the library and the watch page (US-1 to US-4)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from app.application.ports import MetadataFetcher, VideoRepository, WatchProgressRepository
from app.domain.errors import DuplicateVideoError, VideoNotFoundError
from app.domain.video import Video
from app.domain.video_url import parse_video_url
from app.domain.watch_progress import WatchProgress

Clock = Callable[[], datetime]


@dataclass(frozen=True, slots=True)
class LibraryItem:
    """A video together with how far it has been watched (None if never played)."""

    video: Video
    progress: WatchProgress | None


class VideoFilter(StrEnum):
    CONTINUE = "continue"  # glossary: Continue watching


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
    def __init__(self, videos: VideoRepository, progress: WatchProgressRepository) -> None:
        self._videos = videos
        self._progress = progress

    def __call__(self, filter: VideoFilter | None = None) -> list[LibraryItem]:
        if filter is VideoFilter.CONTINUE:
            return [
                LibraryItem(video, progress)
                for progress in self._progress.list_in_progress()
                if (video := self._videos.get(progress.video_id)) is not None
            ]
        videos = self._videos.list_recent()
        progress = self._progress.get_many(video.id for video in videos)
        return [LibraryItem(video, progress.get(video.id)) for video in videos]


class GetVideo:
    def __init__(self, videos: VideoRepository, progress: WatchProgressRepository) -> None:
        self._videos = videos
        self._progress = progress

    def __call__(self, video_id: UUID) -> LibraryItem:
        video = self._videos.get(video_id)
        if video is None:
            raise VideoNotFoundError("This video is not in your library.")
        return LibraryItem(video, self._progress.get(video_id))


class SaveProgress:
    def __init__(
        self, videos: VideoRepository, progress: WatchProgressRepository, clock: Clock
    ) -> None:
        self._videos = videos
        self._progress = progress
        self._clock = clock

    def __call__(
        self, video_id: UUID, position_seconds: float, duration_seconds: float
    ) -> WatchProgress:
        video = self._videos.get(video_id)
        if video is None:
            raise VideoNotFoundError("This video is not in your library.")
        progress = WatchProgress.record(video_id, position_seconds, duration_seconds, self._clock())
        self._progress.save(progress)
        if video.duration_seconds is None:
            self._videos.set_duration(video_id, duration_seconds)
        return progress
