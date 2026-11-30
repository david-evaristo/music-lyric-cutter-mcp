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
uv run pytest -q -k music_lyric_cutter
```

Run from the repository root.

## Architecture

- FastMCP 3.x server using the `src/music_lyric_cutter_mcp/` layout.
- `server.py` configures `stderr` logging, initializes `FastMCP`, and registers `tools.py`, `resources.py`, and `prompts.py`.
- `tools.py` defines the `music_lyric_cutter` MCP wrapper, `SongSegmentationResult` output schema, and `ToolError` mapping; business logic lives in `music_lyric_cutter.py`.
- `config.py` uses `pydantic-settings` with the `MUSIC_LYRIC_CUTTER_MCP_` prefix and loads `.env`.
- Tests use `fastmcp.client.Client(mcp)` and monkeypatch `process_song` or external integrations (`YoutubeDL`, `WhisperModel`, `subprocess.run`).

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
- `process_song` writes `audio-completo/`, `legenda-completo/`, and `segmentos/` under `output_root`.
