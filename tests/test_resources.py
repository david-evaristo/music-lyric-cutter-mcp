import json

import pytest

from music_lyric_cutter_mcp.server import settings


@pytest.fixture
def temp_output_root(tmp_path):
    original = settings.output_root
    settings.output_root = tmp_path
    try:
        yield tmp_path
    finally:
        settings.output_root = original


async def test_server_config_resource(client):
    result = await client.read_resource("config://server")
    assert result
    payload = json.loads(result[0].text)
    assert payload["name"] == settings.server_name
    assert payload["version"] == "0.1.0"


async def test_artist_tracks_resource_lists_existing_dirs(client, temp_output_root):
    (temp_output_root / "ac-dc" / "thunderstruck").mkdir(parents=True)
    (temp_output_root / "ac-dc" / "back-in-black").mkdir(parents=True)

    result = await client.read_resource("music://ac-dc/tracks")
    payload = json.loads(result[0].text)
    assert payload["tracks"] == ["back-in-black", "thunderstruck"]


async def test_artist_tracks_resource_missing_artist_returns_empty(client, temp_output_root):
    assert temp_output_root.exists()
    result = await client.read_resource("music://unknown/tracks")
    payload = json.loads(result[0].text)
    assert payload["tracks"] == []


async def test_empty_artist_resource_error(client):
    with pytest.raises(Exception):  # noqa: B017
        await client.read_resource("music:///tracks")
