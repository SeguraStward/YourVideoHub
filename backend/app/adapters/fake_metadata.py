"""A MetadataFetcher that never touches the network.

Used by unit tests and by the E2E suite (YVH_METADATA_PROVIDER=fake), which is why it
lives in the application package rather than under tests/.
"""

from app.domain.errors import ExternalServiceError, VideoUnavailableError
from app.domain.video import VideoMetadata
from app.domain.video_url import VideoRef


class FakeMetadataFetcher:
    def __init__(self) -> None:
        self.unavailable: set[str] = set()
        self.failing = False
        self.calls = 0

    def fetch(self, ref: VideoRef) -> VideoMetadata:
        self.calls += 1
        if self.failing:
            raise ExternalServiceError("Fake metadata service is down.")
        if ref.external_id in self.unavailable:
            raise VideoUnavailableError("This video is unavailable.")
        return VideoMetadata(
            title=f"Fake video {ref.external_id}",
            channel="Fake channel",
            thumbnail_url=f"https://i.ytimg.com/vi/{ref.external_id}/hqdefault.jpg",
        )
