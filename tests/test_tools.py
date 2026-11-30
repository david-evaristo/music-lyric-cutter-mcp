import pytest
from fastmcp.exceptions import ToolError

from music_lyric_cutter_mcp.mcp.schemas import SongSegmentationResult


async def test_music_lyric_cutter_registered(client):
    tools = await client.list_tools()
    names = {tool.name for tool in tools}
    assert names == {"music_lyric_cutter"}
    tool = next(iter(tools))
    assert tool.output_schema is not None


async def test_music_lyric_cutter_calls_service(client, monkeypatch):
    captured_kwargs = {}
    fake_result = SongSegmentationResult(
        status="ok",
        root_dir="/tmp/song",
        audio_path="/tmp/song/audio.mp3",
        subtitles_dir="/tmp/song/subtitles",
        srt_path="/tmp/song/subtitles/artist-song.srt",
        segments_dir="/tmp/song/segments",
        line_count=2,
        cut_count=2,
        timing_source="whisper-transcription",
    )

    def fake_process_song(*_args, **kwargs):
        captured_kwargs.update(kwargs)
        return fake_result

    monkeypatch.setattr(
        "music_lyric_cutter_mcp.services.pipeline.process_song",
        fake_process_song,
    )

    result = await client.call_tool("music_lyric_cutter", {"title": "Song", "artist": "Artist"})

    assert result.data.status == "ok"
    assert result.data.root_dir == "/tmp/song"
    assert result.data.cut_count == 2
    assert captured_kwargs["allow_download"] is False
    assert captured_kwargs["language"] is None


async def test_music_lyric_cutter_rejects_blank_title(client):
    with pytest.raises(ToolError):
        await client.call_tool("music_lyric_cutter", {"title": "   ", "artist": "Artist"})


async def test_music_lyric_cutter_maps_domain_error_to_tool_error(client, monkeypatch):
    def _raise_missing(*_args, **_kwargs):
        raise FileNotFoundError("Local audio file not found: /missing.mp3")

    monkeypatch.setattr(
        "music_lyric_cutter_mcp.services.pipeline.process_song",
        _raise_missing,
    )

    with pytest.raises(ToolError, match="Local audio file not found"):
        await client.call_tool(
            "music_lyric_cutter",
            {"title": "Song", "artist": "Artist", "audio_path": "/missing.mp3"},
        )
