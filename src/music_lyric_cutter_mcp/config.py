"""Application configuration loaded from environment variables."""

from __future__ import annotations

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Music Lyric Cutter MCP server."""

    model_config = SettingsConfigDict(
        env_prefix="MUSIC_LYRIC_CUTTER_MCP_",
        env_file=".env",
        extra="ignore",
    )

    server_name: str = "Music Lyric Cutter MCP"
    log_level: str = "INFO"
    output_root: Path = Path.home() / "music-lyric-cutter-output"
    segmentation_timeout_seconds: float = 900.0
    whisper_model: str = "tiny"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    min_segment_duration_seconds: float = 1.0

    @field_validator("output_root", mode="after")
    @classmethod
    def _expand_output_root(cls, value: Path) -> Path:
        """Expand user home directory in `output_root`."""
        return value.expanduser()


settings = Settings()
