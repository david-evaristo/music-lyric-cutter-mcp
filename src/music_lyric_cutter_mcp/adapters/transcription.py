"""Audio transcription using faster-whisper and SRT subtitle generation."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path

from faster_whisper import WhisperModel

from music_lyric_cutter_mcp.services.srt import seconds_to_srt
from music_lyric_cutter_mcp.utils.text import slugify

logger = logging.getLogger(__name__)


@lru_cache(maxsize=4)
def _get_model(model_name: str, device: str, compute_type: str) -> WhisperModel:
    """Load and cache a `WhisperModel` instance, preferring local cache first.

    Args:
        model_name: Whisper model identifier.
        device: Target compute device (e.g. `"cpu"` or `"cuda"`).
        compute_type: Quantization / compute type (e.g. `"int8"`).

    Returns:
        Loaded `WhisperModel` instance.
    """
    logger.info("Loading Whisper model: %s", model_name)
    try:
        return WhisperModel(
            model_name,
            device=device,
            compute_type=compute_type,
            local_files_only=True,
        )
    except Exception:
        logger.info("Model %s not found in local cache; downloading...", model_name)
        return WhisperModel(model_name, device=device, compute_type=compute_type)


def transcribe_audio(
    audio_path: str | Path,
    subtitles_dir: str | Path,
    artist: str = "",
    title: str = "",
    model_name: str = "tiny",
    language: str | None = None,
    device: str = "cpu",
    compute_type: str = "int8",
) -> Path:
    """Transcribe an audio file and write an SRT subtitle file.

    Args:
        audio_path: Path to the input audio file.
        subtitles_dir: Directory where the generated SRT file will be saved.
        artist: Artist name used to build the output filename.
        title: Song title used to build the output filename.
        model_name: `faster-whisper` model identifier.
        language: Optional ISO language code; auto-detected when `None`.
        device: Target compute device for Whisper.
        compute_type: Quantization / compute type for Whisper.

    Returns:
        Path to the generated SRT file.

    Raises:
        FileNotFoundError: If `audio_path` does not exist.
    """
    source = Path(audio_path)
    if not source.exists():
        raise FileNotFoundError(f"Audio file not found: {source}")

    out_dir = Path(subtitles_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    model = _get_model(model_name, device, compute_type)
    logger.info("Starting audio transcription for %s", source)

    segments, _ = model.transcribe(
        str(source),
        language=language,
        beam_size=1,
        vad_filter=False,
        word_timestamps=False,
        condition_on_previous_text=False,
    )

    if artist or title:
        filename = f"{slugify(artist)}-{slugify(title)}.srt"
    else:
        filename = "transcription.srt"

    srt_path = out_dir / filename
    with srt_path.open("w", encoding="utf-8") as file:
        for index, segment in enumerate(segments, start=1):
            start_ts = seconds_to_srt(segment.start)
            end_ts = seconds_to_srt(segment.end)
            file.write(f"{index}\n")
            file.write(f"{start_ts} --> {end_ts}\n")
            file.write(f"{segment.text.strip()}\n\n")

    logger.info("Transcription completed: %s", srt_path)
    return srt_path
