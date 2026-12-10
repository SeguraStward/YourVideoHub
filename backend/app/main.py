"""Composition root: builds the FastAPI app from settings."""

from fastapi import FastAPI

from app import __version__
from app.api import health
from app.api.problems import install_problem_handlers
from app.config import Settings
from app.spa import mount_spa


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(
        title="YourVideoHub",
        version=__version__,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )
    install_problem_handlers(app)
    app.include_router(health.router, prefix="/api")
    if settings.static_dir is not None:
        mount_spa(app, settings.static_dir)
    return app
