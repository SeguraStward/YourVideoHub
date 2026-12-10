"""US-1 and US-2 through HTTP, with a real SQLite database and fake metadata."""

from fastapi.testclient import TestClient

from app.adapters.fake_metadata import FakeMetadataFetcher
from app.config import Settings
from app.main import create_app

PROBLEM_JSON = "application/problem+json"


def add(client: TestClient, url: str) -> dict[str, object]:
    response = client.post("/api/videos", json={"url": url, "mode": "embed"})
    assert response.status_code == 201, response.text
    body: dict[str, object] = response.json()
    return body


def test_us1_add_video_returns_201_with_the_video(client: TestClient) -> None:
    response = client.post(
        "/api/videos", json={"url": "https://youtu.be/dQw4w9WgXcQ", "mode": "embed"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["external_id"] == "dQw4w9WgXcQ"
    assert body["provider"] == "youtube"
    assert body["title"] == "Fake video dQw4w9WgXcQ"
    assert body["channel"] == "Fake channel"
    assert body["playback_mode"] == "embedded"
    assert body["source_url"] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert body["created_at"].endswith("Z")


def test_us1_mode_defaults_to_embed(client: TestClient) -> None:
    response = client.post("/api/videos", json={"url": "https://youtu.be/dQw4w9WgXcQ"})

    assert response.status_code == 201


def test_us1_duplicate_returns_409_pointing_to_existing_video(client: TestClient) -> None:
    first = add(client, "https://youtu.be/dQw4w9WgXcQ")

    response = client.post(
        "/api/videos", json={"url": "https://m.youtube.com/watch?v=dQw4w9WgXcQ&t=9"}
    )

    assert response.status_code == 409
    assert response.headers["content-type"] == PROBLEM_JSON
    assert response.json()["code"] == "duplicate_video"
    assert response.json()["existing_id"] == first["id"]


def test_us1_invalid_url_returns_422(client: TestClient) -> None:
    response = client.post("/api/videos", json={"url": "javascript:alert(1)"})

    assert response.status_code == 422
    assert response.headers["content-type"] == PROBLEM_JSON
    assert response.json()["code"] == "invalid_url"
    assert response.json()["detail"]


def test_us1_non_youtube_url_returns_422_unsupported_provider(client: TestClient) -> None:
    response = client.post("/api/videos", json={"url": "https://vimeo.com/123"})

    assert response.status_code == 422
    assert response.json()["code"] == "unsupported_provider"


def test_us1_unavailable_video_returns_422(
    client: TestClient, metadata: FakeMetadataFetcher
) -> None:
    metadata.unavailable.add("dQw4w9WgXcQ")

    response = client.post("/api/videos", json={"url": "https://youtu.be/dQw4w9WgXcQ"})

    assert response.status_code == 422
    assert response.json()["code"] == "video_unavailable"


def test_us1_provider_down_returns_502(client: TestClient, metadata: FakeMetadataFetcher) -> None:
    metadata.failing = True

    response = client.post("/api/videos", json={"url": "https://youtu.be/dQw4w9WgXcQ"})

    assert response.status_code == 502
    assert response.json()["code"] == "provider_unreachable"


def test_request_body_validation_errors_are_problem_details(client: TestClient) -> None:
    response = client.post("/api/videos", json={"mode": "teleport"})

    assert response.status_code == 422
    assert response.headers["content-type"] == PROBLEM_JSON
    assert response.json()["code"] == "validation_error"
    assert len(response.json()["errors"]) == 2


def test_us2_empty_library(client: TestClient) -> None:
    response = client.get("/api/videos")

    assert response.status_code == 200
    assert response.json() == {"items": []}


def test_us2_lists_most_recently_added_first(client: TestClient) -> None:
    older = add(client, "https://youtu.be/aaaaaaaaaaa")
    newer = add(client, "https://youtu.be/bbbbbbbbbbb")

    items = client.get("/api/videos").json()["items"]

    assert [v["id"] for v in items] == [newer["id"], older["id"]]


def test_us2_library_survives_an_app_restart(client: TestClient, settings: Settings) -> None:
    added = add(client, "https://youtu.be/dQw4w9WgXcQ")

    with TestClient(create_app(settings, metadata_fetcher=FakeMetadataFetcher())) as restarted:
        items = restarted.get("/api/videos").json()["items"]

    assert [v["id"] for v in items] == [added["id"]]
