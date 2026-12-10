"""Structured JSON logs and request ids (SPEC §8 Observability)."""

import json
import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.fake_metadata import FakeMetadataFetcher
from app.config import Settings
from app.main import create_app
from app.observability import JsonFormatter, request_id_var

HEX32 = re.compile(r"^[0-9a-f]{32}$")


def format_record(record: logging.LogRecord) -> dict[str, object]:
    line = JsonFormatter().format(record)
    assert "\n" not in line  # one event per line
    data: dict[str, object] = json.loads(line)
    return data


def make_record(msg: str = "hello", **extra: object) -> logging.LogRecord:
    record = logging.LogRecord("app.test", logging.INFO, __file__, 1, msg, None, None)
    record.__dict__.update(extra)
    return record


class TestJsonFormatter:
    def test_writes_one_json_object_per_line(self) -> None:
        data = format_record(make_record())

        assert data["message"] == "hello"
        assert data["level"] == "info"
        assert data["logger"] == "app.test"
        assert isinstance(data["time"], str) and data["time"].endswith("Z")

    def test_includes_extra_fields(self) -> None:
        data = format_record(make_record(video_id="abc", attempts=2))

        assert data["video_id"] == "abc"
        assert data["attempts"] == 2

    def test_drops_uvicorns_terminal_colour_duplicate(self) -> None:
        data = format_record(make_record(color_message="\x1b[36mhello\x1b[0m"))

        assert "color_message" not in data

    def test_includes_the_current_request_id(self) -> None:
        token = request_id_var.set("req-123")
        try:
            data = format_record(make_record())
        finally:
            request_id_var.reset(token)

        assert data["request_id"] == "req-123"

    def test_includes_the_exception_traceback(self) -> None:
        try:
            raise ValueError("boom")
        except ValueError:
            import sys

            record = make_record()
            record.exc_info = sys.exc_info()

        data = format_record(record)

        assert "ValueError: boom" in str(data["exception"])


@pytest.fixture
def app_client(tmp_path: Path) -> TestClient:
    app = create_app(Settings(data_dir=tmp_path), metadata_fetcher=FakeMetadataFetcher())

    def boom() -> None:
        raise RuntimeError("unexpected failure")

    app.add_api_route("/api/boom", boom)
    return TestClient(app, raise_server_exceptions=False)


class TestRequestIds:
    def test_every_response_gets_a_request_id(self, app_client: TestClient) -> None:
        with app_client:
            response = app_client.get("/api/videos")

        assert HEX32.match(response.headers["x-request-id"])

    def test_a_valid_incoming_request_id_is_reused(self, app_client: TestClient) -> None:
        with app_client:
            response = app_client.get("/api/videos", headers={"X-Request-ID": "proxy-abc.123"})

        assert response.headers["x-request-id"] == "proxy-abc.123"

    @pytest.mark.parametrize("bad", ["has spaces", "x" * 200, "inject\nnewline", ""])
    def test_an_unsafe_incoming_request_id_is_replaced(
        self, app_client: TestClient, bad: str
    ) -> None:
        with app_client:
            response = app_client.get("/api/videos", headers={"X-Request-ID": bad})

        assert HEX32.match(response.headers["x-request-id"])


class TestAccessLog:
    def test_each_request_is_logged_once_with_its_outcome(
        self, app_client: TestClient, caplog: pytest.LogCaptureFixture
    ) -> None:
        with app_client, caplog.at_level(logging.INFO, logger="app.access"):
            response = app_client.get("/api/videos?secret=dont-log-me")

        records = [r for r in caplog.records if r.name == "app.access"]
        assert len(records) == 1
        record = records[0]
        assert record.__dict__["method"] == "GET"
        assert record.__dict__["path"] == "/api/videos"  # no query string: it may hold secrets
        assert record.__dict__["status"] == 200
        assert record.__dict__["duration_ms"] >= 0
        assert record.__dict__["request_id"] == response.headers["x-request-id"]

    def test_health_checks_are_logged_at_debug_to_avoid_noise(
        self, app_client: TestClient, caplog: pytest.LogCaptureFixture
    ) -> None:
        with app_client, caplog.at_level(logging.DEBUG, logger="app.access"):
            app_client.get("/api/health")

        (record,) = [r for r in caplog.records if r.name == "app.access"]
        assert record.levelno == logging.DEBUG


class TestUnexpectedErrors:
    def test_return_a_problem_with_the_request_id_and_no_internals(
        self, app_client: TestClient
    ) -> None:
        with app_client:
            response = app_client.get("/api/boom")

        body = response.json()
        assert response.status_code == 500
        assert response.headers["content-type"] == "application/problem+json"
        assert body["code"] == "internal_error"
        assert HEX32.match(body["request_id"])
        assert "unexpected failure" not in response.text  # never leak internals

    def test_are_logged_with_traceback_and_request_id(
        self, app_client: TestClient, caplog: pytest.LogCaptureFixture
    ) -> None:
        with app_client, caplog.at_level(logging.ERROR):
            response = app_client.get("/api/boom")

        errors = [r for r in caplog.records if r.levelno == logging.ERROR and r.exc_info]
        assert len(errors) == 1
        assert errors[0].__dict__["request_id"] == response.json()["request_id"]
