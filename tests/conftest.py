import pytest
from fastmcp.client import Client

from music_lyric_cutter_mcp.server import mcp


@pytest.fixture
async def client():
    async with Client(mcp) as c:
        yield c
