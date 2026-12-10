from pathlib import Path

from fastapi.testclient import TestClient

from app.adapters.fake_metadata import FakeMetadataFetcher
from app.adapters.youtube_oembed import YouTubeOEmbedFetcher
from app.config import Settings
from app.main import create_app


def test_uses_youtube_oembed_by_default(tmp_path: Path) -> None:
    with TestClient(create_app(Settings(data_dir=tmp_path))) as client:
        assert isinstance(client.app.state.services.metadata_fetcher, YouTubeOEmbedFetcher)  # type: ignore[attr-defined]


def test_fake_metadata_provider_can_be_selected_for_e2e(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path, metadata_provider="fake")

    with TestClient(create_app(settings)) as client:
        assert isinstance(client.app.state.services.metadata_fetcher, FakeMetadataFetcher)  # type: ignore[attr-defined]


def test_creates_the_database_file_in_the_data_dir(tmp_path: Path) -> None:
    with TestClient(create_app(Settings(data_dir=tmp_path / "nested" / "data"))):
        pass

    assert (tmp_path / "nested" / "data" / "yourvideohub.db").is_file()
