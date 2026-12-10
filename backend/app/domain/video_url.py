"""Turn a pasted link into a provider + video id (glossary: Source URL, External id)."""

import re
from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import parse_qs, urlsplit

from app.domain.errors import InvalidUrlError, UnsupportedProviderError

_YOUTUBE_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
_YOUTUBE_SHORT_HOST = "youtu.be"
_NOCOOKIE_HOSTS = {"youtube-nocookie.com", "www.youtube-nocookie.com"}
_PATH_ID_PREFIXES = ("shorts", "live", "embed")


class Provider(StrEnum):
    YOUTUBE = "youtube"


@dataclass(frozen=True, slots=True)
class VideoRef:
    """A video identified independently of how its link was written."""

    provider: Provider
    external_id: str
    canonical_url: str


def parse_video_url(raw: str) -> VideoRef:
    """Parse a pasted link. Raises InvalidUrlError or UnsupportedProviderError."""
    text = raw.strip()
    if not text or any(c.isspace() for c in text):
        raise InvalidUrlError("Paste a link to a video.")
    if "://" not in text and ":" not in text.split("/", 1)[0]:
        text = f"https://{text}"

    parts = urlsplit(text)
    if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
        raise InvalidUrlError("Only http(s) links are supported.")

    host = parts.hostname.lower()
    if host in _YOUTUBE_HOSTS | _NOCOOKIE_HOSTS or host == _YOUTUBE_SHORT_HOST:
        return _youtube_ref(_youtube_id(host, parts.path, parts.query))
    raise UnsupportedProviderError("Only YouTube links can be watched online for now.")


def _youtube_id(host: str, path: str, query: str) -> str:
    segments = [s for s in path.split("/") if s]
    candidate: str | None = None
    if host == _YOUTUBE_SHORT_HOST:
        candidate = segments[0] if len(segments) == 1 else None
    elif segments == ["watch"]:
        candidate = parse_qs(query).get("v", [None])[0]
    elif len(segments) == 2 and segments[0] in _PATH_ID_PREFIXES:
        candidate = segments[1]

    if candidate is None or not _YOUTUBE_ID.match(candidate):
        raise InvalidUrlError("This YouTube link does not point to a single video.")
    return candidate


def _youtube_ref(video_id: str) -> VideoRef:
    return VideoRef(
        provider=Provider.YOUTUBE,
        external_id=video_id,
        canonical_url=f"https://www.youtube.com/watch?v={video_id}",
    )
