"""MCP tool definitions and structured output schemas."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated, Literal

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import BaseModel, Field

from music_lyric_cutter_mcp import music_lyric_cutter
from music_lyric_cutter_mcp.config import Settings


class SongSegmentationResult(BaseModel):
    """Structured output returned by ``music_lyric_cutter``."""

    status: Literal["ok"]
    root_dir: str = Field(description="Root output directory for the processed song.")
    audio_path: str = Field(description="Path to the source audio file used.")
    subtitles_dir: str = Field(description="Directory containing generated subtitles.")
    srt_path: str = Field(description="Path to the generated SRT subtitle file.")
    segments_dir: str = Field(description="Directory containing per-line MP3 segments.")
    line_count: int = Field(ge=0, description="Number of subtitle intervals after merging.")
    cut_count: int = Field(ge=0, description="Number of MP3 segment files created.")
    timing_source: str = Field(description="Source used to generate line timestamps.")


def register_tools(mcp: FastMCP, settings: Settings) -> None:
    """Register MCP tools on the FastMCP server instance."""

    @mcp.tool(
        name="music_lyric_cutter",
        title="Transcribe and cut a song into per-line audio segments",
        description=(
            "Uses a local audio file or downloads an authorized YouTube candidate, "
            "transcribes it to SRT with faster-whisper, and cuts one MP3 segment per line."
        ),
        annotations={
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
        timeout=settings.segmentation_timeout_seconds,
    )
    async def music_lyric_cutter_tool(
        title: Annotated[str, Field(min_length=1, description="Song title")],
        artist: Annotated[str, Field(min_length=1, description="Artist name")],
        audio_path: Annotated[
            str | None,
            Field(
                default=None,
                description="Path to a local audio file; if omitted, searches YouTube.",
            ),
        ] = None,
        allow_download: Annotated[
            bool,
            Field(
                default=True,
                description="Authorize downloading the matched source; use only with permission.",
            ),
        ] = True,
        ctx: Context | None = None,
    ) -> SongSegmentationResult:
        if ctx is not None:
            await ctx.report_progress(progress=0, total=1)

        try:
            raw_result = await asyncio.to_thread(
                music_lyric_cutter.process_song,
                title=title,
                artist=artist,
                output_root=settings.output_root,
                audio_path=Path(audio_path) if audio_path is not None else None,
                allow_download=allow_download,
            )
        except (FileNotFoundError, ValueError, RuntimeError) as exc:
            raise ToolError(str(exc)) from exc

        if ctx is not None:
            await ctx.report_progress(progress=1, total=1)

        return SongSegmentationResult.model_validate(raw_result)
