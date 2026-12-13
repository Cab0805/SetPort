import csv
import struct
import threading
import urllib.parse as up
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest
import soundfile as sf

import setport as s

ID = "AAAAAAAAAAAAAAAAAAAAAA"
base = "https://open.spotify.com/playlist/" + ID
T = {
    "title": "Luar (Léo Remix)",
    "artists": ["Água", "Léo"],
    "ms": 1000,
    "bpm": 120,
    "url": "",
}


def song(path, fmt="WAV", sub="PCM_16", secs=1):
    with sf.SoundFile(
        str(path), mode="w", samplerate=44100, channels=2, format=fmt, subtype=sub
    ) as f:
        f.buffer_write(
            struct.pack("<ii", -536870912, 8388608) * 44100 * secs, dtype="int32"
        )
    return path


def playlist(*tracks):
    return {"name": "Teste", "url": "", "tracks": list(tracks or [T]), "own": True}


def run(folder, pl=None, **opts):
    events = []
    result = s.prepare(pl or playlist(), folder, progress=events.append, **opts)
    return result, events


def test_link():
    for v in [
        base + "?si=xyz",
        base.replace("/playlist", "/intl-pt/playlist"),
        "spotify:playlist:" + ID,
    ]:
        assert s.playlist_id(v) == ID
    for v in [
        "",
        base + "x",
        base.replace("open.", "fake."),
        base.replace("playlist", "track"),
        "file:///test",
        base + "/foo",
    ]:
        with pytest.raises(ValueError):
            s.playlist_id(v)


def test_pkce():
    auth = s.Auth()
    with pytest.raises(ValueError):
        auth.start("x")
    qs = up.parse_qs(up.urlsplit(auth.start("0" * 32)).query)
    assert qs["code_challenge_method"] == ["S256"] and "client_secret" not in qs
    assert qs["redirect_uri"] == [s.REDIRECT]
    with pytest.raises(ValueError):
        auth.finish("wrong", "abc")

    def post(url, **kwargs):
        assert url.startswith("https://accounts.spotify.com") and qs["code_challenge"][
            0
        ] == s.challenge(kwargs["form"]["code_verifier"])
        return {"access_token": "key", "expires_in": 3600}

    auth.finish(qs["state"][0], "abc", post)
    assert auth.token() == "key"
    with pytest.raises(ValueError):
        auth.finish(qs["state"][0], "abc", post)
    auth.clear()
    with pytest.raises(ValueError):
        auth.token()


@pytest.mark.parametrize("owner,own", [("me", True), ("other", False)])
def test_paginated(owner, own):
    def api(url, **kwargs):
        assert url.startswith("https://api.spotify.com/") and kwargs["token"] == "key"
        if url.endswith("/me"):
            return {"id": "me"}
        if "/items?" not in url:
            return {
                "owner": {"id": owner},
                "name": "Festa",
                "external_urls": {"spotify": base},
            }
        offset = int(up.parse_qs(up.urlsplit(url).query)["offset"][0])
        if offset == 0:
            return {
                "items": [
                    {
                        "item": {
                            "type": "track",
                            "artists": [{"name": "Mix"}],
                            "name": "Sol",
                            "duration_ms": 220000,
                        }
                    },
                    {"item": None},
                ],
                "total": 4,
                "next": "https://example.org/",
            }
        assert offset == 2
        return {
            "items": [
                {"track": {"type": "track", "artists": [{"name": "T"}], "name": "Dia"}},
                {"item": {"type": "episode", "name": "Talk"}},
            ],
            "total": 4,
            "next": None,
        }

    pl = s.spotify(base, "key", api)
    assert pl["own"] is own and len(pl["tracks"]) == 4
    assert pl["tracks"][0]["artists"] == ["Mix"] and pl["tracks"][2]["title"] == "Dia"
    assert pl["tracks"][1]["skip"] and pl["tracks"][3]["skip"]


def test_csv():
    pl = s.csv_list(
        'Track Name,Artist Name(s),Duration (ms),Tempo\n"Dia, Sol",A;B,125000,129.99'
    )
    assert pl["tracks"][0]["artists"] == ["A", "B"] and pl["tracks"][0]["ms"] == 125000
    assert s.csv_list("Título;Artista\nLua;Tom")["tracks"][0]["title"] == "Lua"
    with pytest.raises(ValueError):
        s.csv_list("Artist,XX\nA,B")
    with pytest.raises(ValueError):
        s.csv_list("")
    with pytest.raises(ValueError):
        s.csv_list("Artist,Title\n")


def test_match():
    assert s.match(T, "Luar - Leo Remix", "AGUA", 1020)
    assert s.match(T, "Luar (Leo Remix)", "Agua, Leo", 1000)
    assert not s.match(T, "Luar - Leo Remix", "Agua", 22000)
    assert not s.match(T, "Luar", "Agua", 1000)
    assert not s.match(T, "Luar - Leo Remix", "Aguado", 1000)
    assert not s.match(T, "Luar - Leo Remix", "Leo", 1000)


def test_safe_names():
    assert s.safe("../A:*<|>\n").strip(". ") == "A"
    assert s.safe("AUX").upper() != "AUX"


def test_real_pcm_and_repeat(tmp_path):
    lib = tmp_path / "library"
    lib.mkdir()
    song(lib / "Agua - Luar.wav")
    song(lib / "01 - Agua - Luar (Leo Remix).wav")
    best = song(lib / "Agua - Luar - Leo Remix.flac", "FLAC", "PCM_24")
    (lib / "bad.flac").write_text("INVALID")
    (lib / "unknown.txt").write_text("INVALID")
    r, ev = run(tmp_path, playlist(T, T, dict(T, title="Noite")), library=lib)
    assert len(ev) >= 3
    p = Path(r["folder"])
    assert len(list(p.glob("*.wav"))) == 2 and r["ok"] == 2
    assert [row["state"] for row in r["rows"]] == ["ok", "ok", "missing"]
    dest = next(p.glob("01*wav"))
    with wave.open(str(dest)) as w:
        assert (
            w.getsampwidth() == 3
            and w.getframerate() == 44100
            and w.getnframes() == 44100
        )
        assert w.readframes(1) == bytes.fromhex("0000e0008000")
    assert best.exists() and best.read_bytes()[:4] == b"fLaC"
    assert [
        a
        for a in (p / "Set.m3u8").read_text(encoding="utf-8").splitlines()
        if not a.startswith("#")
    ] == [q.name for q in sorted(p.glob("*.wav"))]
    report = list(
        csv.DictReader(
            (p / "Faixas.csv").read_text(encoding="utf-8-sig").splitlines(),
            delimiter=";",
        )
    )
    assert len(report) == 3 and "Noite" in str(report[-1])
    r2, _ = run(tmp_path, library=lib, mode="original")
    assert (
        p != Path(r2["folder"])
        and next(Path(r2["folder"]).glob("*.flac")).read_bytes() == best.read_bytes()
    )


def test_lossy(tmp_path):
    lib = tmp_path / "lib"
    lib.mkdir()
    mp3 = song(lib / "Agua - Luar (Leo Remix).mp3", "MP3", "MPEG_LAYER_III")
    r, _ = run(tmp_path, library=lib, mode="original")
    assert next(Path(r["folder"]).glob("*.mp3")).read_bytes() == mp3.read_bytes()
    r, _ = run(tmp_path, library=lib, lossless=True)
    assert r["ok"] == 0


def test_manual_and_dangerous_fields(tmp_path):
    f = song(tmp_path / "music.wav")
    pl = playlist(dict(T, title="=1+2", artists=["@a"]))
    r, _ = run(tmp_path, pl, manual={0: f})
    report = (Path(r["folder"]) / "Faixas.csv").read_text(encoding="utf-8-sig")
    assert "'=1+2" in report and "'@a" in report
    assert r["ok"] == 1
    r, _ = run(tmp_path, manual={0: tmp_path / "none"})
    assert r["ok"] == 0 and r["rows"][0]["state"] == "error"


def test_cancel(tmp_path):
    st = threading.Event()
    st.set()
    r, _ = run(tmp_path, stop=st)
    assert r["stopped"] and r["ok"] == 0


def test_alac_metadata(monkeypatch):
    audio = SimpleNamespace(
        info=SimpleNamespace(
            codec="alac",
            length=2,
            sample_rate=48000,
            channels=2,
            bitrate=900000,
            bits_per_sample=24,
        )
    )
    monkeypatch.setattr(s.mutagen, "File", lambda p: audio)
    src = s.inspect_audio(Path("teste.m4a"))
    assert src.lossless and "24 bits" in src.details


def test_public_playlist_without_credentials():
    import json

    item = {
        "uri": "spotify:track:" + ID,
        "title": "Teste",
        "subtitle": "A, B",
        "duration": 1000,
    }
    entity = {"id": ID, "type": "playlist", "name": "Set", "trackList": [item, item]}

    def fetch(url):
        assert url == "https://open.spotify.com/embed/playlist/" + ID
        data = {"props": {"pageProps": {"state": {"data": {"entity": entity}}}}}
        return '<script id="__NEXT_DATA__">' + json.dumps(data) + "</script>"

    result = s.public_playlist(base + "?si=abc", fetch)
    assert not result["own"]
    assert [t["artists"] for t in result["tracks"]] == [["A", "B"], ["A", "B"]]
    with pytest.raises(ValueError):
        s.public_playlist(base, lambda _: "<html></html>")
    with pytest.raises(ValueError):
        s.public_playlist("https://example.net/playlist/" + ID, fetch)
