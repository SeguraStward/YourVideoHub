"""The oEmbed adapter, tested against a fake HTTP transport (no network)."""

from collections.abc import Callable

import httpx2
import pytest

from app.adapters.youtube_oembed import YouTubeOEmbedFetcher
from app.domain.errors import ExternalServiceError, VideoUnavailableError
from app.domain.video import VideoMetadata
from app.domain.video_url import parse_video_url

REF = parse_video_url("https://youtu.be/dQw4w9WgXcQ")
# Trimmed copy of a real response (2026-12-10).
REAL_RESPONSE = {
    "title": "Rick Astley - Never Gonna Give You Up (Official Video) (4K Remaster)",
    "author_name": "Rick Astley",
    "author_url": "https://www.youtube.com/@RickAstleyYT",
    "type": "video",
    "provider_name": "YouTube",
    "thumbnail_url": "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
}


def fetcher_returning(handler: Callable[[httpx2.Request], httpx2.Response]) -> YouTubeOEmbedFetcher:
    return YouTubeOEmbedFetcher(httpx2.Client(transport=httpx2.MockTransport(handler)))


def test_maps_oembed_fields_to_metadata() -> None:
    fetcher = fetcher_returning(lambda _: httpx2.Response(200, json=REAL_RESPONSE))

    assert fetcher.fetch(REF) == VideoMetadata(
        title=REAL_RESPONSE["title"],
        channel="Rick Astley",
        thumbnail_url="https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
    )


def test_requests_the_canonical_url_as_json() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=REAL_RESPONSE)

    fetcher_returning(handler).fetch(REF)

    assert seen[0].url.host == "www.youtube.com"
    assert seen[0].url.path == "/oembed"
    assert seen[0].url.params["url"] == REF.canonical_url
    assert seen[0].url.params["format"] == "json"


@pytest.mark.parametrize("status", [400, 401, 403, 404])
def test_client_errors_mean_the_video_is_unavailable(status: int) -> None:
    fetcher = fetcher_returning(lambda _: httpx2.Response(status))

    with pytest.raises(VideoUnavailableError):
        fetcher.fetch(REF)


@pytest.mark.parametrize("status", [429, 500, 503])
def test_server_errors_and_rate_limits_are_service_errors(status: int) -> None:
    fetcher = fetcher_returning(lambda _: httpx2.Response(status))

    with pytest.raises(ExternalServiceError):
        fetcher.fetch(REF)


def test_network_failure_is_a_service_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("no route", request=request)

    with pytest.raises(ExternalServiceError):
        fetcher_returning(handler).fetch(REF)


@pytest.mark.parametrize(
    "body",
    [b"not json", b"[]", b'{"title": 3}', b'{"author_name": "x"}'],
)
def test_unexpected_body_is_a_service_error(body: bytes) -> None:
    fetcher = fetcher_returning(lambda _: httpx2.Response(200, content=body))

    with pytest.raises(ExternalServiceError):
        fetcher.fetch(REF)


def test_missing_thumbnail_is_allowed() -> None:
    body = {k: v for k, v in REAL_RESPONSE.items() if k != "thumbnail_url"}
    fetcher = fetcher_returning(lambda _: httpx2.Response(200, json=body))

    assert fetcher.fetch(REF).thumbnail_url is None
