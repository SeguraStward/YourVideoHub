from fastapi.testclient import TestClient

from app import __version__


def test_health_reports_ok_version_and_database(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__, "database": "ok"}


def test_unknown_api_route_returns_problem_details(client: TestClient) -> None:
    response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["status"] == 404
    assert body["title"] == "Not Found"


def test_health_returns_503_when_database_is_unreachable(client: TestClient) -> None:
    from sqlalchemy import create_engine

    from app.adapters.fake_metadata import FakeMetadataFetcher
    from app.container import Container

    broken = create_engine("sqlite:////nonexistent-dir/yvh.db")
    client.app.state.services = Container(broken, FakeMetadataFetcher())  # type: ignore[attr-defined]

    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json()["code"] == "database_unreachable"
