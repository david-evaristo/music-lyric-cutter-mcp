"""Audio segmentation utilities powered by FFmpeg."""

from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


def cut_audio_segments(
    audio_path: str | Path,
    segments_dir: str | Path,
    segments: list[tuple[float, float]],
    timeout: float = 300.0,
) -> list[Path]:
    """Cut an audio file into individual MP3 segments using FFmpeg.

    Args:
        audio_path: Path to the source audio file.
        segments_dir: Directory where MP3 segment files will be written.
        segments: List of `(start, end)` intervals in seconds.
        timeout: Maximum execution time in seconds per FFmpeg invocation.

    Returns:
        List of paths to the generated MP3 segment files.

    Raises:
        RuntimeError: If `ffmpeg` is missing or a segment fails or times out.
    """
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg executable was not found in PATH.")

    source = str(audio_path)
    out_dir = Path(segments_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    created_files: list[Path] = []
    segment_index = 0
    for start, end in segments:
        duration = float(end - start)
        if duration <= 0:
            logger.warning("Skipping interval with non-positive duration (%s).", duration)
            continue

        output_file = out_dir / f"segment_{segment_index:03d}.mp3"
        cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            str(start),
            "-i",
            source,
            "-t",
            str(duration),
            "-vn",
            "-c:a",
            "libmp3lame",
            "-q:a",
            "2",
            str(output_file),
        ]

        try:
            subprocess.run(cmd, check=True, timeout=timeout, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            logger.error("ffmpeg failed on segment %d: %s", segment_index, exc.stderr)
            raise RuntimeError(
                f"ffmpeg failed while cutting segment {segment_index}: {exc.stderr}"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            logger.error("ffmpeg timed out on segment %d", segment_index)
            raise RuntimeError(f"ffmpeg timed out on segment {segment_index}") from exc

        created_files.append(output_file)
        logger.info("Created segment %d: %s", segment_index, output_file)
        segment_index += 1

    return created_files
