# Music Lyric Cutter MCP

MCP server (FastMCP + uv) for song transcription and per-line audio segmentation over `stdio` transport.

## Development

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=music_lyric_cutter_mcp
uv lock --locked
uv run fastmcp run src/music_lyric_cutter_mcp/server.py
uv run music-lyric-cutter-mcp
```

## `music_lyric_cutter` Tool

The `music_lyric_cutter` tool runs the complete segmentation pipeline:

1. **Audio Resolution**: Uses a local `audio_path` or searches YouTube via `yt-dlp` and downloads the best matching audio when `allow_download=True`.
2. **Transcription**: Transcribes audio to SRT using `faster-whisper` (configurable model/device/compute type and optional `language`).
3. **Segmentation**: Merges short intervals and cuts individual MP3 segments per line using `ffmpeg`.

### Output Layout

Artifacts are written under `<output_root>/<artist-slug>/<song-slug>/` (directories are created automatically if missing):

- `full-audio/`: Downloaded source audio (when downloaded).
- `subtitles/`: Generated `.srt` subtitle file.
- `segments/`: Per-line MP3 segment files (`segment_000.mp3`, ...).

### Internal Architecture

- `server.py`: `FastMCP` server factory (`create_server`), entrypoint (`main`), and `stderr` logging configuration.
- `config.py`: `pydantic-settings` configuration (`MUSIC_LYRIC_CUTTER_MCP_` prefix).
- `mcp/`: MCP protocol layer (`schemas.py`, `tools.py`, `resources.py`, `prompts.py`).
- `services/`: Domain orchestration (`pipeline.py`, `srt.py`).
- `adapters/`: External media and processing integrations (`youtube.py`, `transcription.py`, `ffmpeg.py`).
- `utils/`: Shared generic utilities (`text.py`).

### Configuration

Environment variables (prefix `MUSIC_LYRIC_CUTTER_MCP_`):

| Variable | Default | Description |
|---|---|---|
| `SERVER_NAME` | `Music Lyric Cutter MCP` | MCP server display name |
| `LOG_LEVEL` | `INFO` | Logging level (written to `stderr`) |
| `OUTPUT_ROOT` | `~/music-lyric-cutter-output` | Root directory for generated artifacts |
| `SEGMENTATION_TIMEOUT_SECONDS` | `900.0` | MCP tool execution timeout in seconds |
| `WHISPER_MODEL` | `tiny` | `faster-whisper` model identifier |
| `WHISPER_DEVICE` | `cpu` | Compute device for `faster-whisper` |
| `WHISPER_COMPUTE_TYPE` | `int8` | Compute/quantization type for `faster-whisper` |
| `MIN_SEGMENT_DURATION_SECONDS` | `1.0` | Minimum segment duration before merging |

### MCP Client Configuration

Example `mcpServers` entry using `uvx` pinned to a release tag:

```json
{
  "mcpServers": {
    "music-lyric-cutter": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/david-evaristo/music-lyric-cutter-mcp.git@v0.1.0",
        "music-lyric-cutter-mcp"
      ],
      "env": {
        "MUSIC_LYRIC_CUTTER_MCP_OUTPUT_ROOT": "~/music-lyric-cutter-output"
      }
    }
  }
}
```
