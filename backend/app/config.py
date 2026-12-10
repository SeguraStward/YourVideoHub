from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, read from ``YVH_*`` environment variables."""

    model_config = SettingsConfigDict(env_prefix="YVH_")

    data_dir: Path = Path("/data")
    static_dir: Path | None = None
    log_level: str = "info"
