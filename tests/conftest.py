import pytest
from fastmcp.client import Client

from music_lyric_cutter_mcp.config import Settings
from music_lyric_cutter_mcp.server import create_server


@pytest.fixture
def test_settings(tmp_path):
    return Settings(output_root=tmp_path)


@pytest.fixture
async def client(test_settings):
    server = create_server(test_settings)
    async with Client(server) as c:
        yield c
