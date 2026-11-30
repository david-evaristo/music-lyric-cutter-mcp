import json

import pytest
from mcp.shared.exceptions import MCPError


async def test_server_config_resource(client, test_settings):
    result = await client.read_resource("config://server")
    assert result
    payload = json.loads(result[0].text)
    assert payload["name"] == test_settings.server_name
    assert payload["version"] == "0.1.1"
    assert payload["output_root"] == str(test_settings.output_root)


async def test_artists_resource_lists_existing_dirs(client, test_settings):
    (test_settings.output_root / "50-cent").mkdir(parents=True)
    (test_settings.output_root / "ac-dc").mkdir(parents=True)

    result = await client.read_resource("music://artists")
    payload = json.loads(result[0].text)
    assert payload["artists"] == ["50-cent", "ac-dc"]


async def test_artist_tracks_resource_lists_existing_dirs(client, test_settings):
    (test_settings.output_root / "ac-dc" / "thunderstruck").mkdir(parents=True)
    (test_settings.output_root / "ac-dc" / "back-in-black").mkdir(parents=True)

    result = await client.read_resource("music://ac-dc/tracks")
    payload = json.loads(result[0].text)
    assert payload["tracks"] == ["back-in-black", "thunderstruck"]


async def test_artist_tracks_resource_missing_artist_returns_empty(client, test_settings):
    assert test_settings.output_root.exists()
    result = await client.read_resource("music://unknown/tracks")
    payload = json.loads(result[0].text)
    assert payload["tracks"] == []


async def test_empty_artist_resource_error(client):
    with pytest.raises(MCPError):
        await client.read_resource("music:///tracks")
