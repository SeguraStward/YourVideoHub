from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, read from ``YVH_*`` environment variables."""

    model_config = SettingsConfigDict(env_prefix="YVH_")

    data_dir: Path = Path("data")  # the Docker image sets /data
    static_dir: Path | None = None
    log_level: str = "info"
    metadata_provider: Literal["oembed", "fake"] = "oembed"  # "fake" is for E2E tests

    @property
    def database_path(self) -> Path:
        return self.data_dir / "yourvideohub.db"
