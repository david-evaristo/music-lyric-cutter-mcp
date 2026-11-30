# AGENTS.md

## Commands

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=music_lyric_cutter_mcp
uv lock --locked
uv run fastmcp run src/music_lyric_cutter_mcp/server.py
uv run music-lyric-cutter-mcp
```

Focused verification:

```bash
uv run pytest -q tests/test_tools.py
uv run pytest -q -k pipeline
```

Run from the repository root.

## Architecture

- FastMCP 3.x server using the `src/music_lyric_cutter_mcp/` layout.
- `server.py` exposes `create_server()` and `main()` (which configures `stderr` logging) and registers `mcp/tools.py`, `mcp/resources.py`, and `mcp/prompts.py`.
- `mcp/schemas.py` defines `SongSegmentationResult` output schema.
- `mcp/tools.py` defines the `music_lyric_cutter` MCP wrapper and `ToolError` mapping; business logic lives in `services/pipeline.py` and `services/srt.py`.
- `adapters/` isolates external integrations: `youtube.py` (`YoutubeDL`), `transcription.py` (`WhisperModel`), and `ffmpeg.py` (`subprocess.run`).
- `config.py` uses `pydantic-settings` with the `MUSIC_LYRIC_CUTTER_MCP_` prefix and loads `.env`.
- Tests use `fastmcp.client.Client(create_server(...))` and monkeypatch `process_song` or external integrations (`YoutubeDL`, `WhisperModel`, `subprocess.run`).

## Important Paths

- `settings.output_root` defaults to `~/music-lyric-cutter-output`.
- Artifacts are written to `output_root`, never to `data/downloads`, `data/audio`, or `data/transcriptions`.

## Prerequisites

- `ffmpeg` must be available in `PATH`.
- `faster-whisper` downloads the Whisper model on first transcription if not cached locally.
- YouTube search and download require network access; unit tests never hit the network.

## Notes

- `strict_input_validation=True` and `mask_error_details=True` are enabled on `FastMCP`.
- Ruff targets Python 3.11 with a 100-character line limit.
- `process_song` automatically creates `output_root` and writes `full-audio/`, `subtitles/`, and `segments/` under `<output_root>/<artist-slug>/<song-slug>/`.
