"""MCP prompt templates."""

from __future__ import annotations

from fastmcp import FastMCP

from music_lyric_cutter_mcp.config import Settings, settings

_TRUE_VALUES = {"1", "true", "yes", "y"}
_FALSE_VALUES = {"0", "false", "no", "n"}


def _as_bool(value: str, default: bool) -> bool:
    """Parse a boolean-like string with a fallback default."""
    text = str(value).strip().lower()
    if text in _TRUE_VALUES:
        return True
    if text in _FALSE_VALUES:
        return False
    return default


def register_prompts(mcp: FastMCP, server_settings: Settings | None = None) -> None:
    """Register MCP prompts on the FastMCP server instance.

    Args:
        mcp: Target `FastMCP` server instance.
        server_settings: Optional application runtime settings.
    """
    active_settings = server_settings or settings

    @mcp.prompt(
        title="Segment Song",
        description="Generate a structured prompt to transcribe and segment a song per line.",
    )
    async def segment_song(
        title: str,
        artist: str,
        audio_path: str = "",
        allow_download: str = "",
        language: str = "",
    ) -> str:
        """Transcribe and segment a song per line using the `music_lyric_cutter` tool.

        Args:
            title: Song title.
            artist: Artist name.
            audio_path: Optional local audio file path.
            allow_download: Optional boolean-like string (`"true"` / `"false"`).
            language: Optional ISO language code for Whisper transcription.

        Returns:
            Formatted prompt instructions for the MCP client.
        """
        path = audio_path.strip()
        lang = language.strip()
        args = [
            f"- title: {title.strip()}",
            f"- artist: {artist.strip()}",
            (
                f"- audio_path: {path} (use this local audio file)"
                if path
                else "- audio_path: null (search and download an authorized source)"
            ),
            f"- allow_download: {_as_bool(allow_download, False)}",
            f"- language: {lang if lang else 'null (auto-detect)'}",
        ]

        return (
            f"Segment the song using the `music_lyric_cutter` tool on the "
            f"`{active_settings.server_name}` MCP server with these arguments:\n" + "\n".join(args)
        )
