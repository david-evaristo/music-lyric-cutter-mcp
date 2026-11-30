from types import SimpleNamespace

import pytest

from music_lyric_cutter_mcp import audio_processor, lyric_processor, music_lyric_cutter, providers, utils


def test_utils_normalize_slugify_and_srt_roundtrip(tmp_path):
    assert utils.normalize("Café & Crème!") == "cafe creme"
    assert utils.slugify("50 Cent") == "50-cent"
    assert utils.slugify("   ") == "song"
    assert utils.seconds_to_srt(3661.25) == "01:01:01,250"
    assert utils.srt_to_seconds("01:01:01,250") == pytest.approx(3661.25)

    srt_file = tmp_path / "test.srt"
    srt_file.write_text(
        "1\n00:00:00,000 --> 00:00:00,400\nHi\n\n2\n00:00:00,400 --> 00:00:02,000\nThere\n",
        encoding="utf-8",
    )
    parsed = utils.parse_srt(srt_file)
    assert parsed == [(0.0, 0.4), (0.4, 2.0)]
    assert utils.merge_segments(parsed, min_duration=1.0) == [(0.0, 2.0)]


def test_utils_srt_to_seconds_invalid():
    with pytest.raises(ValueError, match="Invalid SRT timestamp"):
        utils.srt_to_seconds("invalid")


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

    monkeypatch.setattr(lyric_processor, "_get_model", lambda *args: FakeModel())

    srt_path = lyric_processor.transcribe_audio(
        audio_file,
        tmp_path / "subs",
        artist="D-Troit",
        title="Roll With The Punches",
    )
    assert srt_path.name == "d-troit-roll-with-the-punches.srt"
    content = srt_path.read_text(encoding="utf-8")
    assert "00:00:00,000 --> 00:00:01,500" in content
    assert "Hello world" in content


def test_cut_audio_segments_skips_invalid_and_runs_ffmpeg(tmp_path, monkeypatch):
    calls = []

    def fake_run(cmd, **_kwargs):
        calls.append(cmd)
        out_path = cmd[-1]
        with open(out_path, "wb") as f:
            f.write(b"mp3")

    monkeypatch.setattr(audio_processor.shutil, "which", lambda name: "/usr/bin/ffmpeg")
    monkeypatch.setattr(audio_processor.subprocess, "run", fake_run)

    created = audio_processor.cut_audio_segments(
        tmp_path / "audio.mp3",
        tmp_path / "segments",
        [(0.0, 0.0), (1.0, 2.5)],
    )
    assert len(created) == 1
    assert created[0].name == "segment_001.mp3"
    assert len(calls) == 1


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

    monkeypatch.setattr("music_lyric_cutter_mcp.providers.YoutubeDL", FakeYDL)
    selected = providers.search_audio_candidate("Candy Shop", "50 Cent")
    assert selected["webpage_url"] == "https://example.com/2"
    assert selected["_match_score"] > 0.35


def test_process_song_local_audio(tmp_path, monkeypatch):
    audio_file = tmp_path / "local.mp3"
    audio_file.write_bytes(b"mp3")
    srt_file = tmp_path / "out.srt"
    seg_file = tmp_path / "seg_000.mp3"

    monkeypatch.setattr(
        "music_lyric_cutter_mcp.music_lyric_cutter.segment_audio",
        lambda *_args, **_kwargs: ([(0.0, 2.0)], [seg_file], srt_file),
    )

    result = music_lyric_cutter.process_song(
        title="Candy Shop",
        artist="50 Cent",
        output_root=tmp_path / "out",
        audio_path=audio_file,
        allow_download=False,
    )
    assert result["status"] == "ok"
    assert result["line_count"] == 1
    assert result["cut_count"] == 1
    assert result["srt_path"] == str(srt_file)


def test_process_song_rejects_download_when_disabled(tmp_path):
    with pytest.raises(RuntimeError, match="Downloading is disabled"):
        music_lyric_cutter.process_song(
            title="Candy Shop",
            artist="50 Cent",
            output_root=tmp_path,
            audio_path=None,
            allow_download=False,
        )
