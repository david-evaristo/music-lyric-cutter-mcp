"""End-to-end song segmentation pipeline orchestration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from music_lyric_cutter_mcp.audio_processor import segment_audio
from music_lyric_cutter_mcp.config import settings
from music_lyric_cutter_mcp.providers import download_audio, search_audio_candidate
from music_lyric_cutter_mcp.utils import slugify

logger = logging.getLogger(__name__)


def resolve_audio_source(
    allow_download: bool,
    title: str,
    artist: str,
    audio_dir: Path,
) -> Path:
    """Search and download a song's audio when no local file is provided.

    Raises:
        RuntimeError: If downloading is disabled or no matching audio is found.
    """
    if not allow_download:
        raise RuntimeError(
            "Downloading is disabled: provide a local audio_path or set "
            "allow_download=True only if you have permission to download this audio."
        )
    logger.info("Searching audio candidate: %s - %s", title, artist)
    candidate = search_audio_candidate(title, artist)
    return download_audio(candidate["webpage_url"], audio_dir, "audio_original")


def process_song(
    title: str,
    artist: str,
    output_root: Path | None = None,
    audio_path: Path | None = None,
    allow_download: bool = False,
) -> dict[str, Any]:
    """Run the complete song segmentation pipeline.

    The pipeline:
      1. Resolves the audio source (local file or YouTube download via yt-dlp).
      2. Transcribes the audio into an SRT file using faster-whisper.
      3. Merges short intervals and cuts per-line MP3 segments via FFmpeg.

    Args:
        title: Song title.
        artist: Artist name.
        output_root: Root directory where output artifacts will be stored.
            Defaults to ``settings.output_root``.
        audio_path: Optional path to a local audio file.
        allow_download: Whether downloading from YouTube is permitted when
            ``audio_path`` is omitted.

    Returns:
        Dictionary summarizing output directories, counts, and timing source.

    Raises:
        FileNotFoundError: If a provided local ``audio_path`` does not exist.
        ValueError: If ``audio_path`` points to a directory instead of a file.
        RuntimeError: If downloading, transcription, or segmentation fails.
    """
    resolved_root = (output_root or settings.output_root).expanduser()
    artist_slug = slugify(artist)
    song_slug = slugify(title)
    song_dir = resolved_root / artist_slug / song_slug

    audio_dir = song_dir / "audio-completo"
    subtitles_dir = song_dir / "legenda-completo"
    segments_dir = song_dir / "segmentos"

    for directory in (audio_dir, subtitles_dir, segments_dir):
        directory.mkdir(parents=True, exist_ok=True)

    if audio_path is None:
        resolved_audio = resolve_audio_source(allow_download, title, artist, audio_dir)
    else:
        resolved_audio = audio_path.expanduser().resolve()
        if not resolved_audio.exists():
            raise FileNotFoundError(f"Local audio file not found: {resolved_audio}")
        if not resolved_audio.is_file():
            raise ValueError(f"audio_path must be a file: {resolved_audio}")

    merged_segments, created_files, srt_path = segment_audio(
        resolved_audio,
        subtitles_dir,
        segments_dir,
        artist=artist,
        title=title,
    )

    logger.info("Song segmentation completed: %s", song_dir)
    return {
        "status": "ok",
        "root_dir": str(song_dir),
        "audio_path": str(resolved_audio),
        "subtitles_dir": str(subtitles_dir),
        "srt_path": str(srt_path),
        "segments_dir": str(segments_dir),
        "line_count": len(merged_segments),
        "cut_count": len(created_files),
        "timing_source": "whisper-transcription",
    }
