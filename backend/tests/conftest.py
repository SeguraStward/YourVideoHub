from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.fake_metadata import FakeMetadataFetcher
from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "data", static_dir=None)


@pytest.fixture
def metadata() -> FakeMetadataFetcher:
    return FakeMetadataFetcher()


@pytest.fixture
def client(settings: Settings, metadata: FakeMetadataFetcher) -> Iterator[TestClient]:
    with TestClient(create_app(settings, metadata_fetcher=metadata)) as test_client:
        yield test_client
