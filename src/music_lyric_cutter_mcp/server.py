"""FastMCP server entrypoint and registration."""

from __future__ import annotations

import logging
import sys

from fastmcp import FastMCP

from music_lyric_cutter_mcp import __version__
from music_lyric_cutter_mcp.config import settings
from music_lyric_cutter_mcp.prompts import register_prompts
from music_lyric_cutter_mcp.resources import register_resources
from music_lyric_cutter_mcp.tools import register_tools


def _configure_logging(level: str) -> None:
    """Configure root logging to stderr so stdio JSON-RPC transport stays clean."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )


_configure_logging(settings.log_level)

mcp = FastMCP(
    name=settings.server_name,
    instructions=(
        "MCP server for song transcription and per-line audio segmentation. "
        "Use single-operation tools and respect structured outputs."
    ),
    version=__version__,
    strict_input_validation=True,
    mask_error_details=True,
)

register_tools(mcp, settings)
register_resources(mcp, settings)
register_prompts(mcp)


def main() -> None:
    """Run the FastMCP server over stdio transport."""
    mcp.run()


if __name__ == "__main__":
    main()
