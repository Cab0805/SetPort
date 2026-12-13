import subprocess
import threading
from pathlib import Path

import mutagen.mp3
import pytest
import soundfile as sf

import youtube_source as yt
from test_setport import T, playlist, run, song

ID = "AbCdEFgH1_2"
URL = "https://www.youtube.com/watch?v=" + ID
VIDEO = {
    "id": ID,
    "title": "Luar (Léo Remix)",
    "channel": "Água - Topic",
    "duration": 1,
}


def test_link_whitelist():
    for url in [
        URL + "&list=123",
        "https://youtu.be/" + ID + "?t=12",
        "https://music.youtube.com/watch?v=" + ID,
    ]:
        assert yt.video_id(url) == ID
    for url in [
        "",
        ID,
        "file:///x",
        "https://youtube.com@x.org/watch?v=" + ID,
        "https://www.youtube.com/playlist?list=" + ID,
        URL + ";a",
        "https://youtu.be/../../windows",
    ]:
        with pytest.raises(ValueError):
            yt.video_id(url)


def test_match():
    published = dict(
        VIDEO, channel="Label", title="Agua - Luar (Leo Remix) [Official Audio]"
    )
    assert yt.select(T, [published, VIDEO]) == VIDEO
    assert yt.select(T, [published]) == published
    for changes in [
        {"title": "Luar"},
        {"title": "Luar (Other Remix)"},
        {"title": "Luar (Leo Remix) karaoke"},
        {"channel": "Solar"},
        {"duration": 70},
        {"id": "../x"},
        {"live_status": "is_live"},
        {"availability": "premium_only"},
        {"title": "Luar (Leo Remix) Live"},
        {"title": "Luar (Leo Remix) Slowed"},
    ]:
        assert not yt.select(T, [dict(VIDEO, **changes)])
    assert not yt.select(dict(T, title="Luar"), [VIDEO])
    assert yt.select(
        dict(T, title="Luar - Radio Edit"),
        [dict(VIDEO, title="Luar (feat. Leo) [Radio Edit]")],
    )


def sample_video(path):
    subprocess.run(
        [
            yt.ffmpeg(),
            "-v",
            "error",
            "-nostdin",
            "-f",
            "lavfi",
            "-i",
            "color=red:size=160x96:rate=10:duration=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1:sample_rate=48000",
            "-c:a",
            "aac",
            "-c:v",
            "mpeg4",
            str(path),
        ],
        check=True,
    )
    return path


def test_wav_and_video(tmp_path):
    v = sample_video(tmp_path / "a.mp4")
    w = yt.to_wav(v, tmp_path / "b.wav", threading.Event())
    assert w == tmp_path / "b.wav"
    assert sf.info(str(w)).samplerate == 48000 and sf.info(str(w)).subtype == "PCM_24"
    mp3 = yt.to_mp3(v, tmp_path / "c.mp3", threading.Event())
    check_mp3(mp3)
    stop = threading.Event()
    stop.set()
    with pytest.raises(InterruptedError):
        yt.to_wav(v, tmp_path / "c.wav", stop)


def test_audio_first(tmp_path, monkeypatch):
    calls = []

    def fetch(video, temp, kind, stop, update):
        calls.append((video, kind))
        return song(temp / "audio.ogg", "OGG", "VORBIS"), dict(VIDEO, acodec="vorbis")

    monkeypatch.setattr(yt, "search", lambda t: [VIDEO])
    monkeypatch.setattr(yt, "fetch", fetch)
    r, ev = run(tmp_path, online=True)
    assert r["ok"] == 1 and r["rows"][0]["file"].endswith(".wav")
    assert calls == [(ID, "audio")] and r["rows"][0]["source"] == URL
    assert "YouTube" in r["rows"][0]["info"]
    assert any("WAV" in e["message"] for e in ev)
    f = Path(r["folder"])
    assert len(list(f.glob("*.wav"))) == 1 and not list(f.glob("*.mp4"))
    report = (f / "Faixas.csv").read_text(encoding="utf-8-sig")
    assert URL in report and "Beatport" not in report and "Audius" not in report


def check_mp3(path):
    audio = mutagen.mp3.MP3(path).info
    assert 0.95 < audio.length < 1.15
    assert audio.bitrate == 320000 and audio.layer == 3
    assert sf.info(str(path)).format == "MP3"


@pytest.mark.parametrize("mode", ["wav", "mp3"])
def test_mp3_fallback(tmp_path, monkeypatch, mode):
    calls = []

    def fetch(video, temp, which, stop, update):
        calls.append(which)
        return song(temp / "audio.ogg", "OGG", "VORBIS"), VIDEO

    def fail(*args):
        raise ValueError("WAV indisponível")

    monkeypatch.setattr(yt, "to_wav", fail)
    monkeypatch.setattr(yt, "fetch", fetch)
    pl = playlist(dict(T, youtube=VIDEO))
    r, _ = run(tmp_path, pl, online=True, mode=mode)
    assert calls == ["audio"]
    folder = Path(r["folder"])
    assert r["ok"] == 1 and r["rows"][0]["file"].endswith(".mp3")
    check_mp3(folder / r["rows"][0]["file"])
    assert ".mp3" in (folder / "Set.m3u8").read_text(encoding="utf-8")
    assert "320" in (folder / "Faixas.csv").read_text(encoding="utf-8-sig")
    assert not list(folder.glob("*.mp4"))
    if mode == "wav":
        assert run(tmp_path, pl, online=True, fallback=False)[0]["ok"] == 0


def test_alternate_audio(tmp_path, monkeypatch):
    def fetch(video, temp, which, stop, update):
        if which == "audio":
            file = temp / "bad.webm"
            file.write_bytes(b"broken")
            return file, VIDEO
        return song(temp / "other.wav"), VIDEO

    monkeypatch.setattr(yt, "fetch", fetch)
    r, _ = run(tmp_path, playlist(dict(T, youtube=VIDEO)), online=True)
    check_mp3(next(Path(r["folder"]).glob("*.mp3")))


def test_local_mp3(tmp_path):
    src = song(tmp_path / "source.wav")
    r, _ = run(tmp_path, manual={0: src}, mode="mp3")
    check_mp3(next(Path(r["folder"]).glob("*.mp3")))
    with pytest.raises(ValueError):
        run(tmp_path, mode="mp4")


def test_no_match_or_restricted(tmp_path, monkeypatch):
    monkeypatch.setattr(yt, "search", lambda t: [])
    assert run(tmp_path, online=True)[0]["rows"][0]["state"] == "missing"
    monkeypatch.setattr(yt, "search", lambda t: [VIDEO])
    calls = []

    def block(video, temp, kind, stop, update):
        calls.append(kind)
        raise yt.Unavailable("Vídeo indisponível.")

    monkeypatch.setattr(yt, "fetch", block)
    r, _ = run(tmp_path, online=True)
    assert r["ok"] == 0 and calls == ["audio"]
    assert not list(Path(r["folder"]).glob("*.mp4"))
    calls.clear()
    assert run(tmp_path, dict(playlist(), own=False), online=True)[0]["ok"] == 0
    assert not calls


def test_explicit_video(tmp_path, monkeypatch):
    import app

    state = app.State(playlist(), tmp_path)
    m = state.action("video", {"idx": 0, "url": URL})
    assert m["videos"][0] == ID
    assert not state.action("video", {"idx": 0, "url": ""})["videos"]
    with pytest.raises(ValueError):
        state.action("video", {"idx": 1, "url": URL})
    with pytest.raises(ValueError):
        state.action("video", {"idx": 0, "url": "https://elsewhere.com/"})

    def fetch(video, temp, kind, stop, update):
        assert video == ID
        return song(temp / "direct.wav"), VIDEO

    monkeypatch.setattr(yt, "fetch", fetch)
    r, _ = run(tmp_path, online=True, videos={0: ID})
    assert r["ok"] == 1


def test_public_search_and_fetch(tmp_path, monkeypatch):
    class Fake:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def extract_info(self, url, download):
            if not download:
                assert url.startswith("ytsearch") and "Luar" in url
                return {"entries": [VIDEO]}
            self.opts["progress_hooks"][0](
                {"status": "downloading", "total_bytes": 20, "downloaded_bytes": 10}
            )
            assert url == URL
            out = Path(self.opts["outtmpl"].replace("%(ext)s", "webm"))
            out.write_bytes(b"content")
            return dict(VIDEO, requested_downloads=[{"filepath": str(out)}], ext="webm")

    monkeypatch.setattr(yt, "YoutubeDL", Fake)
    assert yt.search(T) == [VIDEO]
    events = []
    file, d = yt.fetch(ID, tmp_path, "audio", threading.Event(), events.append)
    assert file.exists() and events and d["title"] == T["title"]


def test_local_fallback_and_copy(tmp_path, monkeypatch):
    src = song(tmp_path / "source.ogg", "OGG", "VORBIS")

    def fail(*args):
        raise ValueError("Falha ao gerar WAV")

    monkeypatch.setattr(yt, "to_wav", fail)
    r, _ = run(tmp_path, manual={0: src})
    encoded = next(Path(r["folder"]).glob("*.mp3"))
    check_mp3(encoded)
    assert run(tmp_path, manual={0: src}, fallback=False)[0]["ok"] == 0
    r, _ = run(tmp_path, manual={0: encoded}, mode="mp3")
    assert next(Path(r["folder"]).glob("*.mp3")).read_bytes() == encoded.read_bytes()


def test_clip_uses_bundled_ffmpeg(tmp_path, monkeypatch):
    from yt_dlp.postprocessor.ffmpeg import FFmpegPostProcessor

    location = FFmpegPostProcessor._ffmpeg_location
    previous = location.get()

    class Fake:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def extract_info(self, url, download):
            assert location.get() == yt.ffmpeg()
            assert "download_ranges" in self.opts
            assert self.opts.get("force_keyframes_at_cuts")
            assert "pcm_s24le" in self.opts["external_downloader_args"]["ffmpeg_o"]
            (tmp_path / "audio.webm").write_bytes(b"data")
            return dict(VIDEO, ext="webm")

    monkeypatch.setattr(yt, "YoutubeDL", Fake)
    yt.fetch(ID, tmp_path, "audio", threading.Event(), lambda _: None, clip=[5, 6])
    assert location.get() == previous


def test_search_retries_without_audio_suffix(monkeypatch):
    calls = []

    class Search:
        def __init__(self, opts):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def extract_info(self, url, download):
            calls.append(url)
            if len(calls) == 1:
                return {"entries": [None, dict(VIDEO, title="Unrelated song")]}
            return {"entries": [VIDEO, VIDEO]}

    monkeypatch.setattr(yt, "YoutubeDL", Search)
    entries = yt.search(T)
    assert len(calls) == 2 and calls[0].endswith(" audio")
    assert not calls[1].endswith(" audio")
    assert yt.select(T, entries) == VIDEO


def test_automatic_search_tries_next_recording(tmp_path, monkeypatch):
    other = dict(
        VIDEO, id="OtherVideo1", channel="Label", title="Agua - Luar (Leo Remix)"
    )
    calls = []
    folders = []
    monkeypatch.setattr(yt, "search", lambda track: [VIDEO, VIDEO, other])

    def fetch(key, temp, kind, stop, update):
        calls.append((key, kind))
        folders.append(temp)
        if key == ID:
            (temp / "audio.wav").write_bytes(b"partial")
            raise yt.Unavailable("Recording is unavailable")
        assert not (temp / "audio.wav").exists()
        return song(temp / "audio.wav"), other

    monkeypatch.setattr(yt, "fetch", fetch)
    result, events = run(tmp_path, online=True)
    assert result["ok"] == 1
    assert calls == [(ID, "audio"), (other["id"], "audio")]
    assert folders[0] != folders[1]
    assert result["rows"][0]["source"] == yt.WATCH + other["id"]
    assert any("outra versão" in e["message"] for e in events)


def test_cancel_during_automatic_search(tmp_path, monkeypatch):
    stop = threading.Event()

    def search(track):
        stop.set()
        return [VIDEO]

    def fetch(*args, **kwargs):
        pytest.fail("A cancelled search must not download audio")

    monkeypatch.setattr(yt, "search", search)
    monkeypatch.setattr(yt, "fetch", fetch)
    result, _ = run(tmp_path, online=True, stop=stop)
    assert result["stopped"] and result["ok"] == 0


def test_search_connection_error(monkeypatch):
    class Search:
        def __init__(self, opts):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def extract_info(self, *args, **kwargs):
            raise yt.DownloadError("network unavailable")

    monkeypatch.setattr(yt, "YoutubeDL", Search)
    with pytest.raises(ValueError, match="Confira a conexão"):
        yt.search(T)
