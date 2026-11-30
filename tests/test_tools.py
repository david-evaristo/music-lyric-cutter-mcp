import pytest
from fastmcp.exceptions import ToolError


async def test_music_lyric_cutter_registered(client):
    tools = await client.list_tools()
    names = {tool.name for tool in tools}
    assert names == {"music_lyric_cutter"}
    tool = next(iter(tools))
    assert tool.output_schema is not None


async def test_music_lyric_cutter_calls_service(client, monkeypatch):
    fake_result = {
        "status": "ok",
        "root_dir": "/tmp/song",
        "audio_path": "/tmp/song/audio.mp3",
        "subtitles_dir": "/tmp/song/legenda-completo",
        "srt_path": "/tmp/song/legenda-completo/artist-song.srt",
        "segments_dir": "/tmp/song/segmentos",
        "line_count": 2,
        "cut_count": 2,
        "timing_source": "whisper-transcription",
    }
    monkeypatch.setattr(
        "music_lyric_cutter_mcp.music_lyric_cutter.process_song",
        lambda *args, **kwargs: fake_result,
    )

    result = await client.call_tool("music_lyric_cutter", {"title": "Song", "artist": "Artist"})

    assert result.data.status == "ok"
    assert result.data.root_dir == "/tmp/song"
    assert result.data.cut_count == 2


async def test_music_lyric_cutter_maps_domain_error_to_tool_error(client, monkeypatch):
    def _raise_missing(*_args, **_kwargs):
        raise FileNotFoundError("Local audio file not found: /missing.mp3")

    monkeypatch.setattr(
        "music_lyric_cutter_mcp.music_lyric_cutter.process_song",
        _raise_missing,
    )

    with pytest.raises(ToolError, match="Local audio file not found"):
        await client.call_tool(
            "music_lyric_cutter",
            {"title": "Song", "artist": "Artist", "audio_path": "/missing.mp3"},
        )
