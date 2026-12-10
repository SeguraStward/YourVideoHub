from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def spa_client(tmp_path: Path) -> Iterator[TestClient]:
    static = tmp_path / "static"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<html>spa</html>")
    (static / "assets" / "app.js").write_text("console.log('hi')")
    settings = Settings(data_dir=tmp_path / "data", static_dir=static)
    with TestClient(create_app(settings)) as client:
        yield client


def test_serves_index_at_root(spa_client: TestClient) -> None:
    response = spa_client.get("/")

    assert response.status_code == 200
    assert "spa" in response.text


def test_serves_static_assets(spa_client: TestClient) -> None:
    response = spa_client.get("/assets/app.js")

    assert response.status_code == 200
    assert "console.log" in response.text


def test_client_side_routes_fall_back_to_index(spa_client: TestClient) -> None:
    response = spa_client.get("/watch/123")

    assert response.status_code == 200
    assert "spa" in response.text


def test_api_routes_are_not_swallowed_by_spa(spa_client: TestClient) -> None:
    response = spa_client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


def test_path_traversal_does_not_escape_static_dir(spa_client: TestClient) -> None:
    response = spa_client.get("/..%2F..%2Fetc%2Fpasswd")

    assert "root:" not in response.text
