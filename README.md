# Segmentos Musica MCP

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
2. **Transcription**: Transcribes audio to SRT using `faster-whisper` (`tiny`, `int8`, CPU).
3. **Segmentation**: Merges short intervals and cuts individual MP3 segments per line using `ffmpeg`.

### Output Layout

Artifacts are written under `<output_root>/<artist-slug>/<song-slug>/`:

- `audio-completo/`: Downloaded source audio (when downloaded).
- `legenda-completo/`: Generated `.srt` subtitle file.
- `segmentos/`: Per-line MP3 segment files (`segment_000.mp3`, ...).

### Internal Architecture

- `server.py`: FastMCP server initialization and stderr logging configuration.
- `config.py`: `pydantic-settings` configuration (`MUSIC_LYRIC_CUTTER_MCP_` prefix).
- `tools.py`: `music_lyric_cutter` MCP tool wrapper, `ToolError` mapping, and `SongSegmentationResult` output schema.
- `resources.py`: `config://server` and `music://{artist}/tracks` MCP resources.
- `prompts.py`: `segment_song` MCP prompt.
- `music_lyric_cutter.py`: Pipeline orchestration (`process_song`).
- `providers.py`: YouTube search and download via `yt-dlp`.
- `lyric_processor.py`: Audio transcription to SRT via `faster-whisper`.
- `audio_processor.py`: Audio cutting via `ffmpeg`.
- `utils.py`: Text normalization, slugification, and SRT helpers.

### Configuration

Environment variables (prefix `MUSIC_LYRIC_CUTTER_MCP_`):

| Variable | Default | Description |
|---|---|---|
| `SERVER_NAME` | `Segmentos Musica MCP` | MCP server display name |
| `LOG_LEVEL` | `INFO` | Logging level (written to `stderr`) |
| `OUTPUT_ROOT` | `~/music-lyric-cutter-output` | Root directory for generated artifacts |
| `SEGMENTATION_TIMEOUT_SECONDS` | `900.0` | MCP tool execution timeout in seconds |
