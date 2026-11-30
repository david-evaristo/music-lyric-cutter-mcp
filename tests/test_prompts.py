def _prompt_text(result) -> str:
    return "\n".join(
        message.content.text if hasattr(message.content, "text") else str(message.content)
        for message in result.messages
    )


async def test_list_prompts(client):
    prompts = await client.list_prompts()
    names = {prompt.name for prompt in prompts}
    assert {"segment_song"} <= names


async def test_segment_song_prompt(client):
    result = await client.get_prompt("segment_song", {"title": "Song", "artist": "Artist"})
    text = _prompt_text(result)
    assert "music_lyric_cutter" in text
    assert "title: Song" in text
    assert "artist: Artist" in text
    assert "audio_path: null" in text
    assert "allow_download: True" in text


async def test_segment_song_prompt_with_local_audio(client):
    result = await client.get_prompt(
        "segment_song",
        {"title": "Song", "artist": "Artist", "audio_path": "/tmp/song.mp3"},
    )
    text = _prompt_text(result)
    assert "audio_path: /tmp/song.mp3" in text
    assert "use this local audio file" in text


async def test_segment_song_prompt_allows_download_false(client):
    result = await client.get_prompt(
        "segment_song",
        {"title": "Song", "artist": "Artist", "allow_download": "no"},
    )
    assert "allow_download: False" in _prompt_text(result)
