"""Application configuration loaded from environment variables."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Segmentos Musica MCP server."""

    model_config = SettingsConfigDict(
        env_prefix="MUSIC_LYRIC_CUTTER_MCP_",
        env_file=".env",
        extra="ignore",
    )

    server_name: str = "Segmentos Musica MCP"
    log_level: str = "INFO"
    output_root: Path = Path.home() / "music-lyric-cutter-output"
    segmentation_timeout_seconds: float = 900.0


settings = Settings()
