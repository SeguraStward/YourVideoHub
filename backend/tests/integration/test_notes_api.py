"""US-5 through HTTP, with a real SQLite database."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

PROBLEM_JSON = "application/problem+json"


@pytest.fixture
def video_id(client: TestClient) -> str:
    response = client.post("/api/videos", json={"url": "https://youtu.be/dQw4w9WgXcQ"})
    assert response.status_code == 201, response.text
    value: str = response.json()["id"]
    return value


def add(client: TestClient, video_id: str, body: str, timestamp: float | None) -> dict[str, object]:
    response = client.post(
        f"/api/videos/{video_id}/notes", json={"body": body, "timestamp_seconds": timestamp}
    )
    assert response.status_code == 201, response.text
    note: dict[str, object] = response.json()
    return note


def bodies(client: TestClient, video_id: str) -> list[object]:
    return [n["body"] for n in client.get(f"/api/videos/{video_id}/notes").json()["items"]]


class TestAddAndList:
    def test_us5_add_returns_201_with_the_note(self, client: TestClient, video_id: str) -> None:
        note = add(client, video_id, "  Key idea  ", 42.5)

        assert note["video_id"] == video_id
        assert note["body"] == "Key idea"
        assert note["timestamp_seconds"] == 42.5
        assert str(note["created_at"]).endswith("Z")
        assert note["created_at"] == note["updated_at"]

    def test_us5_timestamp_is_optional(self, client: TestClient, video_id: str) -> None:
        response = client.post(f"/api/videos/{video_id}/notes", json={"body": "General"})

        assert response.status_code == 201
        assert response.json()["timestamp_seconds"] is None

    def test_us5_lists_general_notes_first_then_by_timestamp(
        self, client: TestClient, video_id: str
    ) -> None:
        add(client, video_id, "late", 300)
        add(client, video_id, "general", None)
        add(client, video_id, "early", 5)

        assert bodies(client, video_id) == ["general", "early", "late"]

    def test_us5_blank_body_returns_422_invalid_note(
        self, client: TestClient, video_id: str
    ) -> None:
        response = client.post(f"/api/videos/{video_id}/notes", json={"body": "   "})

        assert response.status_code == 422
        assert response.headers["content-type"] == PROBLEM_JSON
        assert response.json()["code"] == "invalid_note"
        assert response.json()["detail"] == "A note cannot be empty."

    def test_us5_body_over_10000_characters_returns_422(
        self, client: TestClient, video_id: str
    ) -> None:
        response = client.post(f"/api/videos/{video_id}/notes", json={"body": "x" * 10_001})

        assert response.status_code == 422
        assert response.json()["code"] == "invalid_note"

    @pytest.mark.parametrize("timestamp", [-1, "NaN", "Infinity"])
    def test_rejects_an_impossible_timestamp(
        self, client: TestClient, video_id: str, timestamp: object
    ) -> None:
        response = client.post(
            f"/api/videos/{video_id}/notes", json={"body": "x", "timestamp_seconds": timestamp}
        )

        assert response.status_code == 422
        assert bodies(client, video_id) == []

    def test_unknown_video_returns_404(self, client: TestClient) -> None:
        assert client.get(f"/api/videos/{uuid4()}/notes").json()["code"] == "video_not_found"
        response = client.post(f"/api/videos/{uuid4()}/notes", json={"body": "x"})
        assert response.status_code == 404
        assert response.json()["code"] == "video_not_found"


class TestEdit:
    def test_us5_edits_only_what_is_sent(self, client: TestClient, video_id: str) -> None:
        note = add(client, video_id, "Old", 10)

        response = client.patch(f"/api/notes/{note['id']}", json={"body": "New"})

        assert response.status_code == 200
        assert response.json()["body"] == "New"
        assert response.json()["timestamp_seconds"] == 10
        assert response.json()["updated_at"] >= str(note["updated_at"])

    def test_us5_null_timestamp_makes_it_a_general_note(
        self, client: TestClient, video_id: str
    ) -> None:
        note = add(client, video_id, "Old", 10)

        response = client.patch(f"/api/notes/{note['id']}", json={"timestamp_seconds": None})

        assert response.json()["timestamp_seconds"] is None
        assert response.json()["body"] == "Old"

    def test_a_null_body_is_rejected(self, client: TestClient, video_id: str) -> None:
        note = add(client, video_id, "Old", 10)

        response = client.patch(f"/api/notes/{note['id']}", json={"body": None})

        assert response.status_code == 422
        assert bodies(client, video_id) == ["Old"]

    def test_unknown_note_returns_404(self, client: TestClient) -> None:
        response = client.patch(f"/api/notes/{uuid4()}", json={"body": "x"})

        assert response.status_code == 404
        assert response.json()["code"] == "note_not_found"


class TestDelete:
    def test_us5_deletes_a_note(self, client: TestClient, video_id: str) -> None:
        note = add(client, video_id, "Bye", 1)

        response = client.delete(f"/api/notes/{note['id']}")

        assert response.status_code == 204
        assert response.content == b""
        assert bodies(client, video_id) == []

    def test_unknown_note_returns_404(self, client: TestClient) -> None:
        response = client.delete(f"/api/notes/{uuid4()}")

        assert response.status_code == 404
        assert response.json()["code"] == "note_not_found"
