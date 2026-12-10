"""US-1: add a video to watch online."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from app.adapters.fake_metadata import FakeMetadataFetcher
from app.application.videos import AddVideo, ListVideos
from app.domain.errors import (
    DuplicateVideoError,
    ExternalServiceError,
    InvalidUrlError,
    VideoUnavailableError,
)
from app.domain.video_url import Provider
from tests.fakes import InMemoryVideoRepository

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
FIXED_ID = UUID("00000000-0000-4000-8000-000000000001")


@pytest.fixture
def repo() -> InMemoryVideoRepository:
    return InMemoryVideoRepository()


@pytest.fixture
def metadata() -> FakeMetadataFetcher:
    return FakeMetadataFetcher()


@pytest.fixture
def add_video(repo: InMemoryVideoRepository, metadata: FakeMetadataFetcher) -> AddVideo:
    return AddVideo(repo, metadata, clock=lambda: NOW, new_id=lambda: FIXED_ID)


def test_us1_creates_video_with_metadata(add_video: AddVideo) -> None:
    video = add_video("https://youtu.be/dQw4w9WgXcQ")

    assert video.id == FIXED_ID
    assert video.provider is Provider.YOUTUBE
    assert video.external_id == "dQw4w9WgXcQ"
    assert video.source_url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert video.title == "Fake video dQw4w9WgXcQ"
    assert video.channel == "Fake channel"
    assert video.thumbnail_url == "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg"
    assert video.duration_seconds is None
    assert video.created_at == NOW


def test_us1_saves_the_video(add_video: AddVideo, repo: InMemoryVideoRepository) -> None:
    video = add_video("https://youtu.be/dQw4w9WgXcQ")

    assert repo.list_recent() == [video]


def test_us1_same_video_in_another_url_form_is_a_duplicate(add_video: AddVideo) -> None:
    first = add_video("https://youtu.be/dQw4w9WgXcQ")

    with pytest.raises(DuplicateVideoError) as error:
        add_video("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30")

    assert error.value.existing_id == first.id


def test_us1_duplicate_check_happens_before_calling_metadata(
    add_video: AddVideo, metadata: FakeMetadataFetcher
) -> None:
    add_video("https://youtu.be/dQw4w9WgXcQ")
    calls_before = metadata.calls

    with pytest.raises(DuplicateVideoError):
        add_video("https://youtu.be/dQw4w9WgXcQ")

    assert metadata.calls == calls_before


def test_us1_invalid_url_saves_nothing(add_video: AddVideo, repo: InMemoryVideoRepository) -> None:
    with pytest.raises(InvalidUrlError):
        add_video("not a url")

    assert repo.list_recent() == []


def test_us1_unavailable_video_saves_nothing(
    add_video: AddVideo, repo: InMemoryVideoRepository, metadata: FakeMetadataFetcher
) -> None:
    metadata.unavailable.add("dQw4w9WgXcQ")

    with pytest.raises(VideoUnavailableError):
        add_video("https://youtu.be/dQw4w9WgXcQ")

    assert repo.list_recent() == []


def test_us1_metadata_service_failure_is_reported(
    add_video: AddVideo, metadata: FakeMetadataFetcher
) -> None:
    metadata.failing = True

    with pytest.raises(ExternalServiceError):
        add_video("https://youtu.be/dQw4w9WgXcQ")


def test_us2_lists_most_recently_added_first(
    repo: InMemoryVideoRepository, metadata: FakeMetadataFetcher
) -> None:
    times = iter([NOW, NOW + timedelta(minutes=1)])
    add = AddVideo(repo, metadata, clock=lambda: next(times))
    older = add("https://youtu.be/aaaaaaaaaaa")
    newer = add("https://youtu.be/bbbbbbbbbbb")

    assert ListVideos(repo)() == [newer, older]
