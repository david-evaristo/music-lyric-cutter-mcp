import subprocess
from types import SimpleNamespace

import pytest

from music_lyric_cutter_mcp.adapters import ffmpeg, transcription, youtube
from music_lyric_cutter_mcp.services import pipeline, srt
from music_lyric_cutter_mcp.utils import text


def test_utils_normalize_slugify_and_srt_roundtrip(tmp_path):
    assert text.normalize("Café & Crème!") == "cafe creme"
    assert text.slugify("50 Cent") == "50-cent"
    assert text.slugify("   ") == "song"
    assert srt.seconds_to_srt(3661.25) == "01:01:01,250"
    assert srt.srt_to_seconds("01:01:01,250") == pytest.approx(3661.25)

    srt_file = tmp_path / "test.srt"
    srt_file.write_text(
        "1\n00:00:00,000 --> 00:00:00,400\nHi\n\n2\n00:00:00,400 --> 00:00:02,000\nThere\n",
        encoding="utf-8",
    )
    parsed = srt.parse_srt(srt_file)
    assert parsed == [(0.0, 0.4), (0.4, 2.0)]
    assert srt.merge_segments(parsed, min_duration=1.0) == [(0.0, 2.0)]
    assert srt.merge_segments([]) == []


def test_utils_srt_to_seconds_invalid():
    with pytest.raises(ValueError, match="Invalid SRT timestamp"):
        srt.srt_to_seconds("invalid")


def test_transcribe_audio_writes_srt(tmp_path, monkeypatch):
    audio_file = tmp_path / "song.mp3"
    audio_file.write_bytes(b"fake-audio")

    class FakeModel:
        @staticmethod
        def transcribe(*_args, **_kwargs):
            return [
                SimpleNamespace(start=0.0, end=1.5, text=" Hello world "),
                SimpleNamespace(start=1.5, end=3.2, text=" Second line "),
            ], None

    monkeypatch.setattr(transcription, "_get_model", lambda *_args: FakeModel())

    srt_path = transcription.transcribe_audio(
        audio_file,
        tmp_path / "subs",
        artist="D-Troit",
        title="Roll With The Punches",
    )
    assert srt_path.name == "d-troit-roll-with-the-punches.srt"
    content = srt_path.read_text(encoding="utf-8")
    assert "00:00:00,000 --> 00:00:01,500" in content
    assert "Hello world" in content


def test_transcribe_audio_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="Audio file not found"):
        transcription.transcribe_audio(tmp_path / "missing.mp3", tmp_path / "subs")


def test_cut_audio_segments_skips_invalid_and_numbers_sequentially(tmp_path, monkeypatch):
    calls = []

    def fake_run(cmd, **_kwargs):
        calls.append(cmd)
        out_path = cmd[-1]
        with open(out_path, "wb") as f:
            f.write(b"mp3")

    monkeypatch.setattr(ffmpeg.shutil, "which", lambda _name: "/usr/bin/ffmpeg")
    monkeypatch.setattr(ffmpeg.subprocess, "run", fake_run)

    created = ffmpeg.cut_audio_segments(
        tmp_path / "audio.mp3",
        tmp_path / "segments",
        [(0.0, 0.0), (1.0, 2.5)],
    )
    assert len(created) == 1
    assert created[0].name == "segment_000.mp3"
    assert len(calls) == 1


def test_cut_audio_segments_missing_ffmpeg(tmp_path, monkeypatch):
    monkeypatch.setattr(ffmpeg.shutil, "which", lambda _name: None)
    with pytest.raises(RuntimeError, match="ffmpeg executable was not found"):
        ffmpeg.cut_audio_segments(
            tmp_path / "audio.mp3",
            tmp_path / "segments",
            [(0.0, 1.5)],
        )


def test_cut_audio_segments_handles_subprocess_error_and_timeout(tmp_path, monkeypatch):
    monkeypatch.setattr(ffmpeg.shutil, "which", lambda _name: "/usr/bin/ffmpeg")

    def raise_called_process_error(*_args, **_kwargs):
        raise subprocess.CalledProcessError(1, "ffmpeg", stderr="bad codec")

    monkeypatch.setattr(ffmpeg.subprocess, "run", raise_called_process_error)
    with pytest.raises(RuntimeError, match="ffmpeg failed while cutting segment 0"):
        ffmpeg.cut_audio_segments(tmp_path / "a.mp3", tmp_path / "s", [(0.0, 1.0)])

    def raise_timeout(*_args, **_kwargs):
        raise subprocess.TimeoutExpired("ffmpeg", 1.0)

    monkeypatch.setattr(ffmpeg.subprocess, "run", raise_timeout)
    with pytest.raises(RuntimeError, match="ffmpeg timed out on segment 0"):
        ffmpeg.cut_audio_segments(tmp_path / "a.mp3", tmp_path / "s", [(0.0, 1.0)])


def test_search_audio_candidate_selects_best_match(monkeypatch):
    class FakeYDL:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        @staticmethod
        def extract_info(*_args, **_kwargs):
            return {
                "entries": [
                    {
                        "title": "Unrelated Podcast",
                        "uploader": "Other",
                        "duration": 100,
                        "webpage_url": "https://example.com/1",
                    },
                    {
                        "title": "Candy Shop (Official Audio)",
                        "uploader": "50 Cent",
                        "duration": 200,
                        "webpage_url": "https://example.com/2",
                    },
                ]
            }

    monkeypatch.setattr("music_lyric_cutter_mcp.adapters.youtube.YoutubeDL", FakeYDL)
    selected = youtube.search_audio_candidate("Candy Shop", "50 Cent")
    assert selected["webpage_url"] == "https://example.com/2"
    assert selected["_match_score"] > 0.35


def test_download_audio_creates_mp3_and_validates_output(tmp_path, monkeypatch):
    class FakeYDLSuccess:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        @staticmethod
        def download(_urls):
            (tmp_path / "dl" / "original_audio.mp3").write_bytes(b"mp3")

    monkeypatch.setattr("music_lyric_cutter_mcp.adapters.youtube.YoutubeDL", FakeYDLSuccess)
    out = youtube.download_audio("https://example.com/v", tmp_path / "dl", "original_audio")
    assert out.exists()

    class FakeYDLMissing:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        @staticmethod
        def download(_urls):
            pass

    monkeypatch.setattr("music_lyric_cutter_mcp.adapters.youtube.YoutubeDL", FakeYDLMissing)
    with pytest.raises(RuntimeError, match="expected MP3 file was not created"):
        youtube.download_audio("https://example.com/v", tmp_path / "dl2", "original_audio")


def test_process_song_local_audio_creates_directories(tmp_path, monkeypatch):
    audio_file = tmp_path / "local.mp3"
    audio_file.write_bytes(b"mp3")
    output_root = tmp_path / "nonexistent-root" / "nested"

    def fake_transcribe(_audio, subtitles_dir, **_kwargs):
        srt_file = subtitles_dir / "50-cent-candy-shop.srt"
        srt_file.write_text("1\n00:00:00,000 --> 00:00:02,000\nYeah\n", encoding="utf-8")
        return srt_file

    def fake_cut(_audio, segments_dir, segments):
        seg_file = segments_dir / "segment_000.mp3"
        seg_file.write_bytes(b"mp3")
        return [seg_file] * len(segments)

    monkeypatch.setattr(
        "music_lyric_cutter_mcp.services.pipeline.transcribe_audio",
        fake_transcribe,
    )
    monkeypatch.setattr("music_lyric_cutter_mcp.services.pipeline.cut_audio_segments", fake_cut)

    progress_events = []
    result = pipeline.process_song(
        title="Candy Shop",
        artist="50 Cent",
        output_root=output_root,
        audio_path=audio_file,
        allow_download=False,
        progress_callback=lambda p, t, m: progress_events.append((p, t, m)),
    )
    assert result.status == "ok"
    assert result.line_count == 1
    assert result.cut_count == 1
    assert (output_root / "50-cent" / "candy-shop" / "subtitles").is_dir()
    assert (output_root / "50-cent" / "candy-shop" / "segments").is_dir()
    assert not (output_root / "50-cent" / "candy-shop" / "full-audio").exists()
    assert [p for p, _t, _m in progress_events] == [0, 1, 2, 3]


def test_process_song_rejects_download_when_disabled(tmp_path):
    with pytest.raises(RuntimeError, match="Downloading is disabled"):
        pipeline.process_song(
            title="Candy Shop",
            artist="50 Cent",
            output_root=tmp_path,
            audio_path=None,
            allow_download=False,
        )


def test_process_song_rejects_directory_as_audio_path(tmp_path):
    with pytest.raises(ValueError, match="audio_path must be a file"):
        pipeline.process_song(
            title="Candy Shop",
            artist="50 Cent",
            output_root=tmp_path,
            audio_path=tmp_path,
            allow_download=False,
        )
