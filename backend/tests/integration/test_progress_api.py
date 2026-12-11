"""US-3 and US-4 through HTTP, with a real SQLite database."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

PROBLEM_JSON = "application/problem+json"


def add(client: TestClient, external_id: str = "dQw4w9WgXcQ") -> str:
    response = client.post("/api/videos", json={"url": f"https://youtu.be/{external_id}"})
    assert response.status_code == 201, response.text
    video_id: str = response.json()["id"]
    return video_id


def save(client: TestClient, video_id: str, position: float, duration: float = 600) -> None:
    response = client.put(
        f"/api/videos/{video_id}/progress",
        json={"position_seconds": position, "duration_seconds": duration},
    )
    assert response.status_code == 204, response.text


class TestGetVideo:
    def test_us3_returns_the_video_without_progress_before_playing(
        self, client: TestClient
    ) -> None:
        video_id = add(client)

        response = client.get(f"/api/videos/{video_id}")

        assert response.status_code == 200
        assert response.json()["id"] == video_id
        assert response.json()["external_id"] == "dQw4w9WgXcQ"
        assert response.json()["progress"] is None

    def test_us3_unknown_video_returns_404_problem(self, client: TestClient) -> None:
        response = client.get(f"/api/videos/{uuid4()}")

        assert response.status_code == 404
        assert response.headers["content-type"] == PROBLEM_JSON
        assert response.json()["code"] == "video_not_found"

    def test_malformed_id_returns_422(self, client: TestClient) -> None:
        response = client.get("/api/videos/not-a-uuid")

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"


class TestSaveProgress:
    def test_us4_saved_progress_comes_back_with_the_video(self, client: TestClient) -> None:
        video_id = add(client)

        save(client, video_id, 120.5, 600)
        body = client.get(f"/api/videos/{video_id}").json()

        progress = body["progress"]
        assert progress["position_seconds"] == 120.5
        assert progress["duration_seconds"] == 600
        assert progress["completed"] is False
        assert progress["resume_position_seconds"] == 120.5
        assert progress["updated_at"].endswith("Z")
        assert body["duration_seconds"] == 600  # learned from the player

    def test_us4_at_95_percent_it_is_completed_and_resumes_from_0(self, client: TestClient) -> None:
        video_id = add(client)

        save(client, video_id, 570, 600)
        progress = client.get(f"/api/videos/{video_id}").json()["progress"]

        assert progress["completed"] is True
        assert progress["resume_position_seconds"] == 0

    def test_us4_unknown_video_returns_404(self, client: TestClient) -> None:
        response = client.put(
            f"/api/videos/{uuid4()}/progress",
            json={"position_seconds": 1, "duration_seconds": 600},
        )

        assert response.status_code == 404
        assert response.json()["code"] == "video_not_found"

    @pytest.mark.parametrize(
        "body",
        [
            {"position_seconds": 1, "duration_seconds": 0},
            {"position_seconds": 1, "duration_seconds": -5},
            {"position_seconds": "NaN", "duration_seconds": 600},
            {"position_seconds": 1, "duration_seconds": "Infinity"},
            {"position_seconds": 1},
        ],
        ids=["zero duration", "negative duration", "NaN", "Infinity", "missing duration"],
    )
    def test_us4_rejects_unusable_numbers(
        self, client: TestClient, body: dict[str, object]
    ) -> None:
        video_id = add(client)

        response = client.put(f"/api/videos/{video_id}/progress", json=body)

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"
        assert client.get(f"/api/videos/{video_id}").json()["progress"] is None


class TestContinueWatching:
    def test_us2_library_items_carry_their_progress(self, client: TestClient) -> None:
        video_id = add(client)
        save(client, video_id, 30)

        items = client.get("/api/videos").json()["items"]

        assert items[0]["progress"]["position_seconds"] == 30

    def test_us2_filter_continue_lists_started_unfinished_most_recent_first(
        self, client: TestClient
    ) -> None:
        first = add(client, "aaaaaaaaaaa")
        second = add(client, "bbbbbbbbbbb")
        finished = add(client, "ccccccccccc")
        add(client, "ddddddddddd")  # never played
        save(client, first, 30)
        save(client, second, 30)
        save(client, finished, 599)

        items = client.get("/api/videos", params={"filter": "continue"}).json()["items"]

        assert [item["id"] for item in items] == [second, first]

    def test_unknown_filter_returns_422(self, client: TestClient) -> None:
        response = client.get("/api/videos", params={"filter": "everything"})

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"
