# Code Standardization, Cleanup, and MCP Best Practices Plan

## Goals

- Standardize all identifiers, filenames, docstrings, comments, error/log messages, output directories, and documentation to **English**.
- Clean up the repository root and remove unused files/directories.
- Eliminate duplicated or dead code and resolve current lint/formatting issues.
- Apply **FastMCP 3.x / MCP** best practices for safety, progress reporting, configurability, and testability.
- Ensure all required output directories are automatically created (`mkdir(parents=True, exist_ok=True)`) if they do not exist yet.

---

## 1. Repository Root Cleanup

1. Remove `main.py` (unused PyCharm sample script that also fails `ruff format --check .`).
2. Remove the empty `scripts/` directory.
3. Clean up `.gitignore` by removing the legacy `/data/` entry.
4. Remove `PLAN.md` once all tasks below are implemented and verified.

---

## 2. Full English Standardization

1. **Server display name** (`Segmentos Musica MCP` -> `Music Lyric Cutter MCP`):
   - `src/music_lyric_cutter_mcp/__init__.py`
   - `src/music_lyric_cutter_mcp/config.py`
   - `.env.example`
   - `README.md`
2. **Downloaded audio filename**:
   - `src/music_lyric_cutter_mcp/pipeline.py` (renamed from `music_lyric_cutter.py`): change `"audio_original"` -> `"original_audio"`.
3. **Output subdirectories** (auto-created with `mkdir(parents=True, exist_ok=True)` if missing):
   - `audio-completo/` -> `full-audio/`
   - `legenda-completo/` -> `subtitles/`
   - `segmentos/` -> `segments/`
   - Ensure `output_root`, `<output_root>/<artist-slug>/<song-slug>/`, `full-audio/`, `subtitles/`, and `segments/` are created automatically whenever they do not exist.
   - Update `README.md`, `AGENTS.md`, and tests to reflect the English layout.

---

## 3. Architecture, Naming, and Docstring Standardization

1. **Rename `music_lyric_cutter.py` -> `pipeline.py`**:
   - Eliminates redundant `music_lyric_cutter_mcp.music_lyric_cutter` naming and allows the MCP tool handler in `tools.py` to be named cleanly.
2. **Fix module coupling between `audio_processor.py` and `pipeline.py`**:
   - Keep `audio_processor.py` focused exclusively on FFmpeg cutting (`cut_audio_segments`).
   - Move pipeline orchestration (resolve audio -> transcribe -> parse SRT -> merge intervals -> cut segments) into `pipeline.py`.
3. **Centralize structured output schema in `schemas.py`**:
   - Move `SongSegmentationResult` out of `tools.py` into `src/music_lyric_cutter_mcp/schemas.py`.
   - Have `process_song` return `SongSegmentationResult` directly instead of `dict[str, Any]` followed by `model_validate`.
4. **Standardize docstrings (Google style, Markdown backticks)**:
   - Complete `Args:`, `Returns:`, and `Raises:` sections across all public functions in `pipeline.py`, `audio_processor.py`, `lyric_processor.py`, `providers.py`, `utils.py`, `tools.py`, `resources.py`, and `prompts.py`.
   - Replace RST double-backticks (`` ``name`` ``) with standard single backticks (`` `name` ``).

---

## 4. Bug Fixes and Dead/Duplicated Code Removal

1. **Normalize `output_root` in `config.py`**:
   - Add a Pydantic `@field_validator("output_root")` that resolves `Path.expanduser()` so `pipeline.py` and `resources.py` always operate on the exact same resolved path.
   - Ensure `output_root` and all song subdirectories are created automatically when missing.
2. **Fix segment numbering gaps in `audio_processor.py`**:
   - Use a sequential counter for valid cut segments so skipping a zero/negative-duration interval does not produce gaps (e.g., starting at `segment_001.mp3`).
3. **Sync dependencies between `pyproject.toml` and `fastmcp.json`**:
   - Align the `av>=11,<19` dependency entry across both files (or document/remove if unnecessary).
4. **Fix `pytest-asyncio` deprecation warning**:
   - Add `asyncio_default_fixture_loop_scope = "function"` under `[tool.pytest.ini_options]` in `pyproject.toml`.
5. **Fix current Ruff lint and formatting errors**:
   - Fix `I001` / `E501` in `tests/test_music_lyric_cutter.py`.
   - Replace `pytest.raises(Exception)  # noqa: B017` in `tests/test_resources.py` with the specific MCP exception type.

---

## 5. MCP Best Practices (FastMCP 3.x)

1. **Consistent and safe `allow_download` default**:
   - Use `allow_download: bool = False` consistently across `pipeline.py`, `tools.py`, and `prompts.py` so external network downloads require explicit opt-in (`openWorldHint=True`).
2. **Strict whitespace validation on tool inputs**:
   - Use `StringConstraints(strip_whitespace=True, min_length=1)` for `title` and `artist` in `tools.py` so blank strings (`"   "`) are rejected cleanly.
3. **Multi-stage progress reporting (`ctx.report_progress`)**:
   - Report progress across actual pipeline stages (`0/3` resolving audio, `1/3` transcribing audio, `2/3` cutting segments, `3/3` completed) with descriptive `message` strings, executing blocking stages via `asyncio.to_thread`.
4. **Configurable transcription settings**:
   - Expose optional `language: str | None = None` (auto-detect when `None`) on the `music_lyric_cutter` tool.
   - Add `whisper_model`, `whisper_device`, `whisper_compute_type`, and `min_segment_duration_seconds` to `Settings` (`config.py`) and `.env.example`.
5. **Side-effect-free server factory (`create_server`)**:
   - Add `create_server(server_settings: Settings | None = None) -> FastMCP` in `server.py`.
   - Move `_configure_logging(...)` execution into `main()` so importing `server.py` (e.g., in tests) does not override global logging configuration.
6. **Richer MCP resources and prompt metadata**:
   - Add explicit `title` and `description` metadata to `@mcp.resource` and `@mcp.prompt` decorators.
   - Add a `music://artists` resource to list available processed artist directories under `settings.output_root`.
   - Ensure `prompts.py` uses `settings.server_name` (or avoids hardcoded legacy names) and validates non-empty `title`/`artist`.

---

## 6. Test Suite & Verification

1. **Expand unit and integration test coverage**:
   - Rename `tests/test_music_lyric_cutter.py` -> `tests/test_pipeline.py` (or split per module).
   - Add tests for `providers.download_audio`, `providers.search_audio_candidate` error paths, `audio_processor.cut_audio_segments` error/timeout/missing-ffmpeg paths, `lyric_processor._get_model` fallback, `pipeline.process_song` validation errors and automatic directory creation, and `music://artists` resource.
   - Use `create_server(Settings(output_root=tmp_path))` in `tests/conftest.py` / `tests/test_resources.py` instead of mutating the global `settings` singleton.
2. **Run full verification suite**:
   ```bash
   uv run ruff check .
   uv run ruff format --check .
   uv run pytest -q --cov=music_lyric_cutter_mcp --cov-report=term-missing
   uv lock --locked
   ```
