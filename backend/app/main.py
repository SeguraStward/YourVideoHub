"""Composition root: builds the FastAPI app and wires adapters into use cases."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
from fastapi import FastAPI

from app import __version__
from app.adapters.fake_metadata import FakeMetadataFetcher
from app.adapters.persistence.database import create_db_engine, migrate
from app.adapters.youtube_oembed import YouTubeOEmbedFetcher
from app.api import health, notes, videos
from app.api.dependencies import Services
from app.api.problems import install_problem_handlers
from app.api.security import SecurityHeadersMiddleware
from app.application.ports import MetadataFetcher
from app.config import Settings
from app.container import Container
from app.observability import RequestContextMiddleware, configure_logging
from app.spa import mount_spa

USER_AGENT = f"YourVideoHub/{__version__} (+https://github.com/SeguraStward/YourVideoHub)"


def create_app(
    settings: Settings | None = None, metadata_fetcher: MetadataFetcher | None = None
) -> FastAPI:
    settings = settings or Settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_db_engine(settings.database_path)
        migrate(engine)
        http_client = httpx2.Client(timeout=10, headers={"User-Agent": USER_AGENT})
        services: Services = Container(
            engine=engine,
            metadata_fetcher=metadata_fetcher or _default_fetcher(settings, http_client),
        )
        app.state.services = services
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
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestContextMiddleware)  # added last = outermost: sees everything
    app.include_router(health.router, prefix="/api")
    app.include_router(videos.router, prefix="/api")
    app.include_router(notes.router, prefix="/api")
    if settings.static_dir is not None:
        mount_spa(app, settings.static_dir)
    return app


def _default_fetcher(settings: Settings, client: httpx2.Client) -> MetadataFetcher:
    if settings.metadata_provider == "fake":
        return FakeMetadataFetcher()
    return YouTubeOEmbedFetcher(client)
