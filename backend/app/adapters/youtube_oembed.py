"""MetadataFetcher backed by YouTube's public oEmbed endpoint (ADR-0005; no API key)."""

import httpx2
from pydantic import BaseModel, ValidationError

from app.domain.errors import ExternalServiceError, VideoUnavailableError
from app.domain.video import VideoMetadata
from app.domain.video_url import VideoRef

OEMBED_URL = "https://www.youtube.com/oembed"


class _OEmbedResponse(BaseModel):
    title: str
    author_name: str
    thumbnail_url: str | None = None


class YouTubeOEmbedFetcher:
    def __init__(self, client: httpx2.Client) -> None:
        self._client = client

    def fetch(self, ref: VideoRef) -> VideoMetadata:
        try:
            response = self._client.get(
                OEMBED_URL, params={"url": ref.canonical_url, "format": "json"}
            )
        except httpx2.HTTPError as exc:
            raise ExternalServiceError("Could not reach YouTube.") from exc

        if response.status_code in {400, 401, 403, 404}:
            raise VideoUnavailableError(
                "This video does not exist, is private, or cannot be embedded."
            )
        if response.status_code != 200:
            raise ExternalServiceError(f"YouTube answered with status {response.status_code}.")

        try:
            data = _OEmbedResponse.model_validate_json(response.content)
        except ValidationError as exc:
            raise ExternalServiceError("YouTube sent an unexpected response.") from exc
        return VideoMetadata(
            title=data.title, channel=data.author_name, thumbnail_url=data.thumbnail_url
        )
