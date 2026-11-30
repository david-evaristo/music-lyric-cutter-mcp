"""MCP prompt templates."""

from __future__ import annotations

from fastmcp import FastMCP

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


def register_prompts(mcp: FastMCP) -> None:
    """Register MCP prompts on the FastMCP server instance."""

    @mcp.prompt
    async def segment_song(
        title: str,
        artist: str,
        audio_path: str = "",
        allow_download: str = "",
    ) -> str:
        """Transcribe and segment a song per line using the music_lyric_cutter tool."""
        path = audio_path.strip()
        args = [
            f"- title: {title.strip()}",
            f"- artist: {artist.strip()}",
            (
                f"- audio_path: {path} (use this local audio file)"
                if path
                else "- audio_path: null (search and download an authorized source)"
            ),
            f"- allow_download: {_as_bool(allow_download, True)}",
        ]

        return (
            "Segment the song using the `music_lyric_cutter` tool on the "
            "`music-lyric-cutter-mcp` MCP server with these arguments:\n" + "\n".join(args)
        )
