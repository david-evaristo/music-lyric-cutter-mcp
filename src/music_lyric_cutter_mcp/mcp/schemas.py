"""Structured output schemas for MCP tools."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class SongSegmentationResult(BaseModel):
    """Structured output returned by the `music_lyric_cutter` tool."""

    status: Literal["ok"]
    root_dir: str = Field(description="Root output directory for the processed song.")
    audio_path: str = Field(description="Path to the source audio file used.")
    subtitles_dir: str = Field(description="Directory containing generated subtitles.")
    srt_path: str = Field(description="Path to the generated SRT subtitle file.")
    segments_dir: str = Field(description="Directory containing per-line MP3 segments.")
    line_count: int = Field(ge=0, description="Number of subtitle intervals after merging.")
    cut_count: int = Field(ge=0, description="Number of MP3 segment files created.")
    timing_source: str = Field(description="Source used to generate line timestamps.")
