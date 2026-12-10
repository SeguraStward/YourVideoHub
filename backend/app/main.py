"""Composition root: builds the FastAPI app and wires adapters into use cases."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
from fastapi import FastAPI

from app import __version__
from app.adapters.fake_metadata import FakeMetadataFetcher
from app.adapters.persistence.database import create_db_engine, migrate
from app.adapters.youtube_oembed import YouTubeOEmbedFetcher
from app.api import health, videos
from app.api.problems import install_problem_handlers
from app.application.ports import MetadataFetcher
from app.config import Settings
from app.spa import mount_spa

USER_AGENT = f"YourVideoHub/{__version__} (+https://github.com/SeguraStward/YourVideoHub)"


def create_app(
    settings: Settings | None = None, metadata_fetcher: MetadataFetcher | None = None
) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_db_engine(settings.database_path)
        migrate(engine)
        app.state.engine = engine
        http_client = httpx2.Client(timeout=10, headers={"User-Agent": USER_AGENT})
        app.state.metadata_fetcher = metadata_fetcher or _default_fetcher(settings, http_client)
        try:
            yield
        finally:
            http_client.close()
            engine.dispose()

    app = FastAPI(
        title="YourVideoHub",
        version=__version__,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
        lifespan=lifespan,
    )
    install_problem_handlers(app)
    app.include_router(health.router, prefix="/api")
    app.include_router(videos.router, prefix="/api")
    if settings.static_dir is not None:
        mount_spa(app, settings.static_dir)
    return app


def _default_fetcher(settings: Settings, client: httpx2.Client) -> MetadataFetcher:
    if settings.metadata_provider == "fake":
        return FakeMetadataFetcher()
    return YouTubeOEmbedFetcher(client)
