"""Text normalization, slugification, and SRT subtitle utilities."""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

_SRT_LINE_PATTERN = re.compile(r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})")
_SRT_TS_PATTERN = re.compile(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})")


def normalize(value: str) -> str:
    """Normalize text to lowercase ASCII words for comparison and slugging."""
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def similarity(a: str, b: str) -> float:
    """Return normalized SequenceMatcher similarity ratio between two strings."""
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()


def slugify(value: str) -> str:
    """Convert text into a filesystem-safe slug, capped at 80 characters."""
    slug = normalize(value).replace(" ", "-")
    return slug[:80] or "song"


def seconds_to_srt(seconds: float) -> str:
    """Format a timestamp in seconds as an SRT timestamp (HH:MM:SS,mmm)."""
    milliseconds = max(0, round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def srt_to_seconds(time_str: str) -> float:
    """Convert an SRT timestamp (HH:MM:SS,mmm) to seconds."""
    match = _SRT_TS_PATTERN.match(time_str.strip())
    if not match:
        raise ValueError(f"Invalid SRT timestamp: {time_str}")
    hours, minutes, secs, millis = map(int, match.groups())
    return hours * 3600 + minutes * 60 + secs + millis / 1000


def parse_srt(srt_path: str | Path) -> list[tuple[float, float]]:
    """Parse an SRT file and return a list of (start, end) intervals in seconds."""
    segments: list[tuple[float, float]] = []
    with Path(srt_path).open(encoding="utf-8") as file:
        for line in file:
            match = _SRT_LINE_PATTERN.match(line.strip())
            if match:
                start_time = srt_to_seconds(match.group(1))
                end_time = srt_to_seconds(match.group(2))
                segments.append((start_time, end_time))
    return segments


def merge_segments(
    segments: list[tuple[float, float]],
    min_duration: float = 1.0,
) -> list[tuple[float, float]]:
    """Merge short segments (< min_duration seconds) into the following segment."""
    cleaned = sorted((s, e) for s, e in segments if e > s)
    if not cleaned:
        return []

    merged: list[tuple[float, float]] = []
    current_start, current_end = cleaned[0]
    for start, end in cleaned[1:]:
        if (current_end - current_start) < min_duration:
            current_end = max(current_end, end)
        else:
            merged.append((current_start, current_end))
            current_start, current_end = start, end

    if current_end > current_start:
        merged.append((current_start, current_end))
    return merged
