"""External media provider integrations (YouTube search and download via yt-dlp)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from yt_dlp import YoutubeDL

from music_lyric_cutter_mcp.utils.text import similarity

logger = logging.getLogger(__name__)


def search_audio_candidate(title: str, artist: str) -> dict[str, Any]:
    """Search YouTube for the best matching official audio candidate.

    Args:
        title: Song title.
        artist: Artist name.

    Returns:
        Metadata dictionary of the selected YouTube entry, including `_match_score`.

    Raises:
        RuntimeError: If no usable candidate is found or match confidence is too low.
    """
    query = f"ytsearch5:{title} {artist} official audio"
    options: Any = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": True,
        "source_address": "0.0.0.0",
    }
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(query, download=False)

    entries = (info or {}).get("entries") or []
    if not entries:
        raise RuntimeError("No audio candidates found on YouTube.")

    ranked: list[tuple[float, dict[str, Any]]] = []
    for item in entries:
        if not item:
            continue
        video_title = item.get("title") or ""
        uploader = item.get("uploader") or item.get("channel") or ""
        duration = item.get("duration")
        video_url = item.get("webpage_url") or item.get("url")
        if not video_url or not duration:
            continue
        item.setdefault("webpage_url", video_url)
        title_score = similarity(title, video_title)
        artist_score = max(
            similarity(artist, uploader),
            similarity(artist, video_title),
        )
        score = (title_score * 0.75) + (artist_score * 0.25)
        ranked.append((score, item))

    if not ranked:
        raise RuntimeError("Found candidates lacked a usable URL or duration.")

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    score, selected = ranked[0]
    if score < 0.35:
        raise RuntimeError(
            "Could not reliably match the recording. "
            "Provide a local audio_path or verify the title and artist."
        )
    selected["_match_score"] = round(score, 3)
    return selected


def download_audio(video_url: str, output_dir: Path, filename: str) -> Path:
    """Download audio from a YouTube URL and convert it to MP3.

    Args:
        video_url: Source YouTube video URL.
        output_dir: Destination directory for the MP3 file.
        filename: Output filename stem (without extension).

    Returns:
        Full path to the downloaded MP3 file.

    Raises:
        RuntimeError: If the download finishes without producing the expected MP3 file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(output_dir / f"{filename}.%(ext)s")
    options: Any = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "source_address": "0.0.0.0",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "0",
            }
        ],
    }
    with YoutubeDL(options) as ydl:
        ydl.download([video_url])

    audio_path = output_dir / f"{filename}.mp3"
    if not audio_path.exists():
        raise RuntimeError("Download completed, but the expected MP3 file was not created.")
    return audio_path
