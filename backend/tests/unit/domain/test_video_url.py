"""US-1: recognise YouTube links in every common form, reject everything else."""

import pytest

from app.domain.errors import InvalidUrlError, UnsupportedProviderError
from app.domain.video_url import Provider, parse_video_url

VIDEO_ID = "dQw4w9WgXcQ"
CANONICAL = f"https://www.youtube.com/watch?v={VIDEO_ID}"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={VIDEO_ID}",
        f"https://youtube.com/watch?v={VIDEO_ID}",
        f"https://m.youtube.com/watch?v={VIDEO_ID}",
        f"http://www.youtube.com/watch?v={VIDEO_ID}",
        f"https://www.youtube.com/watch?feature=share&v={VIDEO_ID}&t=42s",
        f"https://www.youtube.com/watch?v={VIDEO_ID}&list=PL123&index=3",
        f"https://youtu.be/{VIDEO_ID}",
        f"https://youtu.be/{VIDEO_ID}?si=trackingToken&t=10",
        f"https://www.youtube.com/shorts/{VIDEO_ID}",
        f"https://www.youtube.com/live/{VIDEO_ID}?feature=shared",
        f"https://www.youtube.com/embed/{VIDEO_ID}",
        f"https://www.youtube-nocookie.com/embed/{VIDEO_ID}",
        f"  https://youtu.be/{VIDEO_ID}  ",
        f"youtube.com/watch?v={VIDEO_ID}",
        f"WWW.YOUTUBE.COM/watch?v={VIDEO_ID}",
    ],
)
def test_us1_recognises_every_youtube_url_form(url: str) -> None:
    ref = parse_video_url(url)

    assert ref.provider is Provider.YOUTUBE
    assert ref.external_id == VIDEO_ID
    assert ref.canonical_url == CANONICAL


def test_us1_same_video_in_different_forms_gives_equal_refs() -> None:
    assert parse_video_url(f"https://youtu.be/{VIDEO_ID}") == parse_video_url(
        f"https://m.youtube.com/watch?v={VIDEO_ID}&t=5"
    )


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "not a url",
        "ftp://youtube.com/watch?v=dQw4w9WgXcQ",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "https://",
    ],
)
def test_us1_rejects_malformed_or_non_http_urls(url: str) -> None:
    with pytest.raises(InvalidUrlError):
        parse_video_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/",
        "https://www.youtube.com/watch",
        "https://www.youtube.com/watch?v=short",
        "https://www.youtube.com/watch?v=has spaces!",
        "https://www.youtube.com/playlist?list=PL123",
        "https://www.youtube.com/@somechannel",
        "https://youtu.be/",
        f"https://youtu.be/{VIDEO_ID}extra",
    ],
)
def test_us1_rejects_youtube_urls_without_a_valid_video_id(url: str) -> None:
    with pytest.raises(InvalidUrlError):
        parse_video_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://vimeo.com/123456",
        "https://example.com/watch?v=dQw4w9WgXcQ",
        "https://notyoutube.com/watch?v=dQw4w9WgXcQ",
        "https://youtube.com.evil.example/watch?v=dQw4w9WgXcQ",
    ],
)
def test_us1_non_youtube_urls_are_unsupported_for_embedding(url: str) -> None:
    with pytest.raises(UnsupportedProviderError):
        parse_video_url(url)
