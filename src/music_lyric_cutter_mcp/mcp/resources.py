"""MCP resource definitions for server metadata and processed tracks."""

from __future__ import annotations

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ResourceError

from music_lyric_cutter_mcp import __version__
from music_lyric_cutter_mcp.config import Settings
from music_lyric_cutter_mcp.utils.text import slugify


def register_resources(mcp: FastMCP, settings: Settings) -> None:
    """Register MCP resources on the FastMCP server instance.

    Args:
        mcp: Target `FastMCP` server instance.
        settings: Application runtime settings.
    """

    @mcp.resource(
        "config://server",
        title="Server Configuration",
        description="Server name, version, and output root metadata.",
        mime_type="application/json",
    )
    def server_config() -> dict[str, str]:
        """Return server name, version, and output root metadata."""
        return {
            "name": settings.server_name,
            "version": __version__,
            "output_root": str(settings.output_root),
        }

    @mcp.resource(
        "music://artists",
        title="Processed Artists",
        description="List processed artist slugs available under the configured output root.",
        mime_type="application/json",
    )
    async def list_artists(ctx: Context) -> dict[str, object]:
        """List processed artist slugs under `settings.output_root`."""
        artists: list[str] = []
        if settings.output_root.is_dir():
            artists = sorted(
                entry.name for entry in settings.output_root.iterdir() if entry.is_dir()
            )
        return {"artists": artists, "request_id": ctx.request_id}

    @mcp.resource(
        "music://{artist}/tracks",
        title="Artist Tracks",
        description="List processed song slugs for a given artist under output_root.",
        mime_type="application/json",
    )
    async def artist_tracks(artist: str, ctx: Context) -> dict[str, object]:
        """List processed song slugs for a given artist under `settings.output_root`.

        Args:
            artist: Artist name or slug.
            ctx: FastMCP request context.

        Returns:
            JSON-serializable dictionary with `artist`, `tracks`, and `request_id`.

        Raises:
            ResourceError: If `artist` is empty or whitespace-only.
        """
        if not artist.strip():
            raise ResourceError("artist cannot be empty")

        artist_dir = settings.output_root / slugify(artist)
        tracks: list[str] = []
        if artist_dir.is_dir():
            tracks = sorted(entry.name for entry in artist_dir.iterdir() if entry.is_dir())

        return {"artist": artist, "tracks": tracks, "request_id": ctx.request_id}
