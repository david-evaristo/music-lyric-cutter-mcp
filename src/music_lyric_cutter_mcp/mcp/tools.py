"""MCP tool definitions and registration."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field, StringConstraints

from music_lyric_cutter_mcp.config import Settings
from music_lyric_cutter_mcp.mcp.schemas import SongSegmentationResult
from music_lyric_cutter_mcp.services import pipeline

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def register_tools(mcp: FastMCP, settings: Settings) -> None:
    """Register MCP tools on the FastMCP server instance.

    Args:
        mcp: Target `FastMCP` server instance.
        settings: Application runtime settings.
    """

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
    async def music_lyric_cutter(
        title: Annotated[NonEmptyStr, Field(description="Song title")],
        artist: Annotated[NonEmptyStr, Field(description="Artist name")],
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
                default=False,
                description=(
                    "Authorize downloading the matched source when audio_path is omitted; "
                    "use only with permission."
                ),
            ),
        ] = True,
        language: Annotated[
            str | None,
            Field(
                default=None,
                description="Optional ISO language code for transcription; auto-detected if None.",
            ),
        ] = None,
        ctx: Context | None = None,
    ) -> SongSegmentationResult:
        """Transcribe a song and cut per-line MP3 audio segments.

        Args:
            title: Song title.
            artist: Artist name.
            audio_path: Optional path to a local audio file.
            allow_download: Whether downloading from YouTube is authorized.
            language: Optional ISO language code for Whisper transcription.
            ctx: FastMCP request context for progress reporting.

        Returns:
            Structured `SongSegmentationResult` with output paths and counts.

        Raises:
            ToolError: If input validation, audio resolution, transcription, or cutting fails.
        """
        loop = asyncio.get_running_loop()

        def _report_progress(progress: int, total: int, message: str) -> None:
            if ctx is not None:
                asyncio.run_coroutine_threadsafe(
                    ctx.report_progress(progress=progress, total=total, message=message),
                    loop,
                )

        try:
            return await asyncio.to_thread(
                pipeline.process_song,
                title=title,
                artist=artist,
                output_root=settings.output_root,
                audio_path=Path(audio_path) if audio_path is not None else None,
                allow_download=allow_download,
                language=language,
                server_settings=settings,
                progress_callback=_report_progress,
            )
        except (FileNotFoundError, ValueError, RuntimeError) as exc:
            raise ToolError(str(exc)) from exc
