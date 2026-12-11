"""US-2 (library, Continue watching), US-3 (watch page) and US-4 (save progress)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.application.videos import GetVideo, LibraryItem, ListVideos, SaveProgress, VideoFilter
from app.domain.errors import InvalidProgressError, VideoNotFoundError
from app.domain.video import Video, VideoMetadata
from app.domain.video_url import parse_video_url
from app.domain.watch_progress import WatchProgress
from tests.fakes import InMemoryVideoRepository, InMemoryWatchProgressRepository

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


class Library:
    """A small arrangement helper: real use cases wired to in-memory fakes."""

    def __init__(self) -> None:
        self.videos = InMemoryVideoRepository()
        self.progress = InMemoryWatchProgressRepository()
        self.now = NOW
        self.list = ListVideos(self.videos, self.progress)
        self.get = GetVideo(self.videos, self.progress)
        self.save = SaveProgress(self.videos, self.progress, clock=lambda: self.now)

    def add(self, external_id: str, minutes_after: int = 0) -> Video:
        video = Video.create(
            uuid4(),
            parse_video_url(f"https://youtu.be/{external_id}"),
            VideoMetadata(title=external_id, channel="Channel", thumbnail_url=None),
            NOW + timedelta(minutes=minutes_after),
        )
        self.videos.add(video)
        return video

    def watch(self, video: Video, position: float, duration: float = 600) -> WatchProgress:
        self.now += timedelta(minutes=1)
        return self.save(video.id, position, duration)


@pytest.fixture
def library() -> Library:
    return Library()


class TestListVideos:
    def test_us2_lists_most_recently_added_first(self, library: Library) -> None:
        older = library.add("aaaaaaaaaaa", minutes_after=0)
        newer = library.add("bbbbbbbbbbb", minutes_after=1)

        assert library.list() == [LibraryItem(newer, None), LibraryItem(older, None)]

    def test_us2_each_item_carries_its_progress(self, library: Library) -> None:
        video = library.add("aaaaaaaaaaa")
        progress = library.watch(video, 120)

        [item] = library.list()

        assert item.video.id == video.id
        assert item.progress == progress

    def test_us2_continue_watching_is_started_unfinished_most_recent_first(
        self, library: Library
    ) -> None:
        first = library.add("aaaaaaaaaaa")
        second = library.add("bbbbbbbbbbb")
        finished = library.add("ccccccccccc")
        library.add("ddddddddddd")  # never played
        library.watch(first, 60)
        library.watch(second, 60)
        library.watch(finished, 599)

        items = library.list(VideoFilter.CONTINUE)

        assert [item.video.id for item in items] == [second.id, first.id]
        assert all(item.progress is not None for item in items)


class TestGetVideo:
    def test_us3_returns_the_video_with_its_progress(self, library: Library) -> None:
        video = library.add("aaaaaaaaaaa")
        progress = library.watch(video, 120)

        item = library.get(video.id)

        assert item.video.id == video.id
        assert item.progress == progress

    def test_us3_a_video_never_played_has_no_progress(self, library: Library) -> None:
        video = library.add("aaaaaaaaaaa")

        assert library.get(video.id) == LibraryItem(video, None)

    def test_us3_unknown_video_raises_not_found(self, library: Library) -> None:
        with pytest.raises(VideoNotFoundError):
            library.get(uuid4())


class TestSaveProgress:
    def test_us4_saves_the_position_at_the_current_time(self, library: Library) -> None:
        video = library.add("aaaaaaaaaaa")

        saved = library.save(video.id, 42, 600)

        assert saved == WatchProgress.record(video.id, 42, 600, NOW)
        assert library.progress.get(video.id) == saved

    def test_us4_learns_the_duration_from_the_player(self, library: Library) -> None:
        video = library.add("aaaaaaaaaaa")

        library.save(video.id, 42, 212.5)

        assert library.get(video.id).video.duration_seconds == 212.5

    def test_us4_unknown_video_raises_not_found(self, library: Library) -> None:
        unknown: UUID = uuid4()

        with pytest.raises(VideoNotFoundError):
            library.save(unknown, 42, 600)

        assert library.progress.get(unknown) is None

    def test_us4_invalid_numbers_are_rejected_and_nothing_is_saved(self, library: Library) -> None:
        video = library.add("aaaaaaaaaaa")

        with pytest.raises(InvalidProgressError):
            library.save(video.id, 42, 0)

        assert library.progress.get(video.id) is None
        assert library.get(video.id).video.duration_seconds is None
