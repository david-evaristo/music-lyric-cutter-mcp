"""FastMCP server entrypoint and registration."""

from __future__ import annotations

import logging
import sys

from fastmcp import FastMCP

from music_lyric_cutter_mcp import __version__
from music_lyric_cutter_mcp.config import Settings, settings
from music_lyric_cutter_mcp.mcp.prompts import register_prompts
from music_lyric_cutter_mcp.mcp.resources import register_resources
from music_lyric_cutter_mcp.mcp.tools import register_tools


def _configure_logging(level: str) -> None:
    """Configure root logging to stderr so stdio JSON-RPC transport stays clean.

    Args:
        level: Logging level name (e.g. `"INFO"`, `"DEBUG"`).
    """
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )


def create_server(server_settings: Settings | None = None) -> FastMCP:
    """Create and configure a `FastMCP` server instance.

    Args:
        server_settings: Optional `Settings` override; defaults to global `settings`.

    Returns:
        Configured `FastMCP` instance with registered tools, resources, and prompts.
    """
    active_settings = server_settings or settings
    server = FastMCP(
        name=active_settings.server_name,
        instructions=(
            "MCP server for song transcription and per-line audio segmentation. "
            "Use single-operation tools and respect structured outputs."
        ),
        version=__version__,
        strict_input_validation=True,
        mask_error_details=True,
    )

    register_tools(server, active_settings)
    register_resources(server, active_settings)
    register_prompts(server, active_settings)
    return server


mcp = create_server()


def main() -> None:
    """Run the FastMCP server over stdio transport."""
    _configure_logging(settings.log_level)
    mcp.run()


if __name__ == "__main__":
    main()
