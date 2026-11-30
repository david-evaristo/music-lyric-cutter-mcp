"""MCP resource definitions for server metadata and processed tracks."""

from __future__ import annotations

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ResourceError

from music_lyric_cutter_mcp import __version__
from music_lyric_cutter_mcp.config import Settings
from music_lyric_cutter_mcp.utils import slugify


def register_resources(mcp: FastMCP, settings: Settings) -> None:
    """Register MCP resources on the FastMCP server instance."""

    @mcp.resource("config://server", mime_type="application/json")
    def server_config() -> dict[str, str]:
        """Return server name and version metadata."""
        return {"name": settings.server_name, "version": __version__}

    @mcp.resource("music://{artist}/tracks", mime_type="application/json")
    async def artist_tracks(artist: str, ctx: Context) -> dict[str, object]:
        """List processed song slugs for a given artist under output_root."""
        if not artist.strip():
            raise ResourceError("artist cannot be empty")

        artist_dir = settings.output_root / slugify(artist)
        tracks: list[str] = []
        if artist_dir.is_dir():
            tracks = sorted(entry.name for entry in artist_dir.iterdir() if entry.is_dir())

        return {"artist": artist, "tracks": tracks, "request_id": ctx.request_id}
