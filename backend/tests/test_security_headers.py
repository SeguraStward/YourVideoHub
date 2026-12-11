"""Browser security headers on every response (SPEC §8)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.fake_metadata import FakeMetadataFetcher
from app.config import Settings
from app.main import create_app


@pytest.fixture
def spa_client(tmp_path: Path) -> TestClient:
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<html>spa</html>")
    settings = Settings(data_dir=tmp_path / "data", static_dir=static)
    return TestClient(create_app(settings, metadata_fetcher=FakeMetadataFetcher()))


def csp_directives(header: str) -> dict[str, str]:
    parts = (p.strip().split(" ", 1) for p in header.split(";") if p.strip())
    return {p[0]: (p[1] if len(p) > 1 else "") for p in parts}


@pytest.mark.parametrize("path", ["/", "/watch/123", "/api/health", "/api/does-not-exist"])
def test_every_response_has_basic_protections(spa_client: TestClient, path: str) -> None:
    with spa_client:
        headers = spa_client.get(path).headers

    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert headers["cross-origin-opener-policy"] == "same-origin"
    assert "camera=()" in headers["permissions-policy"]


def test_app_pages_get_a_strict_content_security_policy(spa_client: TestClient) -> None:
    with spa_client:
        csp = csp_directives(spa_client.get("/").headers["content-security-policy"])

    assert csp["default-src"] == "'self'"
    # No inline scripts and no CDNs. YouTube's IFrame API loader is the only outside script
    # (it loads iframe_api and one widget script, both from www.youtube.com).
    assert csp["script-src"] == "'self' https://www.youtube.com"
    assert csp["object-src"] == "'none'"
    assert csp["frame-ancestors"] == "'none'"  # nobody may embed YourVideoHub
    # The only page we embed: the privacy-enhanced YouTube player (ADR-0005).
    assert csp["frame-src"] == "https://www.youtube-nocookie.com"
    assert csp["connect-src"] == "'self'"  # the player talks to YouTube, never our page
    assert csp["base-uri"] == "'self'"
    assert csp["form-action"] == "'self'"
    assert csp["img-src"] == "'self' data: https://i.ytimg.com"  # video thumbnails


def test_api_docs_page_keeps_working(spa_client: TestClient) -> None:
    """Swagger UI loads its scripts from a CDN, so it gets its own, looser policy."""
    with spa_client:
        response = spa_client.get("/api/docs")

    csp = csp_directives(response.headers["content-security-policy"])
    assert response.status_code == 200
    assert "https://cdn.jsdelivr.net" in csp["script-src"]
    assert csp["frame-ancestors"] == "'none'"
