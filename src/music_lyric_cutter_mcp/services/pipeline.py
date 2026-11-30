"""End-to-end song segmentation pipeline orchestration."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from music_lyric_cutter_mcp.adapters.ffmpeg import cut_audio_segments
from music_lyric_cutter_mcp.adapters.transcription import transcribe_audio
from music_lyric_cutter_mcp.adapters.youtube import download_audio, search_audio_candidate
from music_lyric_cutter_mcp.config import Settings, settings
from music_lyric_cutter_mcp.mcp.schemas import SongSegmentationResult
from music_lyric_cutter_mcp.services.srt import merge_segments, parse_srt
from music_lyric_cutter_mcp.utils.text import slugify

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, int, str], None]


def resolve_audio_source(
    allow_download: bool,
    title: str,
    artist: str,
    audio_dir: Path,
) -> Path:
    """Search and download a song's audio when no local file is provided.

    Args:
        allow_download: Whether downloading from YouTube is permitted.
        title: Song title.
        artist: Artist name.
        audio_dir: Directory where the downloaded audio will be stored.

    Returns:
        Path to the downloaded MP3 file.

    Raises:
        RuntimeError: If downloading is disabled or no matching audio is found.
    """
    if not allow_download:
        raise RuntimeError(
            "Downloading is disabled: provide a local audio_path or set "
            "allow_download=True only if you have permission to download this audio."
        )
    audio_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Searching audio candidate: %s - %s", title, artist)
    candidate = search_audio_candidate(title, artist)
    return download_audio(candidate["webpage_url"], audio_dir, "original_audio")


def _notify_progress(
    callback: ProgressCallback | None,
    progress: int,
    total: int,
    message: str,
) -> None:
    """Invoke a progress callback if provided."""
    if callback is not None:
        callback(progress, total, message)


def process_song(
    title: str,
    artist: str,
    output_root: Path | None = None,
    audio_path: Path | None = None,
    allow_download: bool = False,
    language: str | None = None,
    server_settings: Settings | None = None,
    progress_callback: ProgressCallback | None = None,
) -> SongSegmentationResult:
    """Run the complete song segmentation pipeline.

    The pipeline:
      1. Resolves the audio source (local file or YouTube download via `yt-dlp`).
      2. Transcribes the audio into an SRT file using `faster-whisper`.
      3. Merges short intervals and cuts per-line MP3 segments via FFmpeg.

    Args:
        title: Song title.
        artist: Artist name.
        output_root: Root directory where output artifacts will be stored.
            Defaults to `settings.output_root`.
        audio_path: Optional path to a local audio file.
        allow_download: Whether downloading from YouTube is permitted when
            `audio_path` is omitted.
        language: Optional ISO language code for transcription; auto-detected if `None`.
        server_settings: Optional `Settings` override for Whisper and segmentation options.
        progress_callback: Optional callback receiving `(progress, total, message)`.

    Returns:
        Structured `SongSegmentationResult` summarizing output paths and counts.

    Raises:
        FileNotFoundError: If a provided local `audio_path` does not exist.
        ValueError: If `audio_path` points to a directory instead of a file.
        RuntimeError: If downloading, transcription, or segmentation fails.
    """
    active_settings = server_settings or settings
    resolved_root = (output_root or active_settings.output_root).expanduser()
    resolved_root.mkdir(parents=True, exist_ok=True)

    song_dir = resolved_root / slugify(artist) / slugify(title)
    audio_dir = song_dir / "full-audio"
    subtitles_dir = song_dir / "subtitles"
    segments_dir = song_dir / "segments"

    for directory in (song_dir, subtitles_dir, segments_dir):
        directory.mkdir(parents=True, exist_ok=True)

    _notify_progress(progress_callback, 0, 3, "Resolving audio source")
    if audio_path is None:
        resolved_audio = resolve_audio_source(allow_download, title, artist, audio_dir)
    else:
        resolved_audio = audio_path.expanduser().resolve()
        if not resolved_audio.exists():
            raise FileNotFoundError(f"Local audio file not found: {resolved_audio}")
        if not resolved_audio.is_file():
            raise ValueError(f"audio_path must be a file: {resolved_audio}")

    _notify_progress(progress_callback, 1, 3, "Transcribing audio to SRT")
    srt_path = transcribe_audio(
        resolved_audio,
        subtitles_dir,
        artist=artist,
        title=title,
        model_name=active_settings.whisper_model,
        language=language,
        device=active_settings.whisper_device,
        compute_type=active_settings.whisper_compute_type,
    )

    _notify_progress(progress_callback, 2, 3, "Cutting per-line MP3 segments")
    raw_segments = parse_srt(srt_path)
    merged_segments = merge_segments(
        raw_segments,
        min_duration=active_settings.min_segment_duration_seconds,
    )
    created_files = cut_audio_segments(resolved_audio, segments_dir, merged_segments)

    _notify_progress(progress_callback, 3, 3, "Segmentation completed")
    logger.info("Song segmentation completed: %s", song_dir)
    return SongSegmentationResult(
        status="ok",
        root_dir=str(song_dir),
        audio_path=str(resolved_audio),
        subtitles_dir=str(subtitles_dir),
        srt_path=str(srt_path),
        segments_dir=str(segments_dir),
        line_count=len(merged_segments),
        cut_count=len(created_files),
        timing_source="whisper-transcription",
    )
