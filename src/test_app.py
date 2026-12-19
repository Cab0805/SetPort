import json
import threading
import time
import urllib.error as ue
import urllib.request as ur
from pathlib import Path

import pytest

import app
from test_setport import T, base, playlist, song


def test_http(tmp_path):
    state = app.State(playlist(), tmp_path)
    server = app.Server(("127.0.0.1", 0), state)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    home = "http://127.0.0.1:" + str(server.server_port)

    def post(action, key=state.key, origin=home, **kw):
        req = ur.Request(
            home + "/api",
            json.dumps(dict(action=action, **kw)).encode(),
            headers={
                "X-SetPort": key,
                "Origin": origin,
                "Content-Type": "application/json",
            },
        )
        return json.load(ur.urlopen(req))

    try:
        with ur.urlopen(home + "/") as r:
            assert b"SetPort" in r.read() and r.status == 200
            assert b"function render" in ur.urlopen(home + "/ui.js").read()
        assert post("state")["playlist"]["name"] == "Teste"
        for kw in [{"key": ""}, {"origin": "https://other.com"}]:
            with pytest.raises(ue.HTTPError) as err:
                post("state", **kw)
            assert err.value.code == 403
        for bad in ["/../app.py", "/callback?code=foo&state="]:
            with pytest.raises(ue.HTTPError):
                ur.urlopen(home + bad)
        assert post("ping")["ok"]
        assert (
            post("csv", body="Artista,Título\nSol,Luz", name="Luz")["playlist"]["name"]
            == "Luz"
        )
        assert post("sample")["playlist"]["name"] == "Teste"
        assert post("login", client="A" * 32)["url"].startswith(
            "https://accounts.spotify.com/"
        )
        assert not post("logout")["connected"]
        with pytest.raises(ue.HTTPError):
            post("spotify", url=base)
        with pytest.raises(ue.HTTPError):
            post("run", online=False)
        with pytest.raises(ue.HTTPError):
            post("unknown")
    finally:
        server.shutdown()
        server.server_close()


def test_flow(tmp_path, monkeypatch):
    state = app.State(playlist(T, dict(T, title="Nova")), tmp_path)
    lib = tmp_path / "lib"
    lib.mkdir()
    f = song(lib / "Agua - Luar (Leo Remix).flac", "FLAC")
    monkeypatch.setattr(app, "choose", lambda kind: f if kind == "file" else lib)
    assert state.action("pick", {"kind": "library"})["library"] == str(lib)
    assert state.action("pick", {"kind": "file", "idx": 1})["manual"][1] == f.name
    assert state.action("pick", {"kind": "destination"})["destination"] == str(lib)
    state.action("run", {"online": False})
    for _ in range(200):
        if not state.action("state", {})["busy"]:
            break
        time.sleep(0.02)
    status = state.action("state", {})
    assert status["result"]["ok"] == 2 and Path(status["result"]["folder"]).is_dir()
    monkeypatch.setattr(app.os, "startfile", lambda path: None, raising=False)
    assert state.action("open", {})["ok"]
    assert not state.action("remove", {"idx": 1})["manual"]
    assert not state.action("remove", {})["library"]
    assert state.action("cancel", {})["ok"]
    with pytest.raises(ValueError):
        state.action("pick", {"kind": "file", "idx": 99})
    with pytest.raises(ValueError):
        state.action("pick", {"kind": "bad"})


def test_bundled_checks():
    assert app.self_test() == 0


def wait_for_export(state):
    deadline = time.monotonic() + 10
    while state.busy and time.monotonic() < deadline:
        time.sleep(0.02)
    assert not state.busy
    assert not state.error
    return state.status()["result"]


def test_reexport_saved_audio_without_online_source(tmp_path, monkeypatch):
    state = app.State(playlist(), tmp_path)
    first = song(tmp_path / "saved.wav")
    state.outputs[0] = first
    state.videos[0] = "AbCdEFgH1_2"

    def no_download(*args, **kwargs):
        pytest.fail("Saved audio must not be downloaded again")

    monkeypatch.setattr(app.core.yt, "save", no_download)
    state.action("run", {"mode": "mp3", "online": True})
    result = wait_for_export(state)
    assert result["ok"] == 1
    output = Path(result["folder"]) / state.rows[0]["file"]
    assert output.suffix == ".mp3" and output.is_file()
    assert first.is_file()
    state.action("run", {"mode": "mp3", "online": False})
    second = wait_for_export(state)
    assert second["ok"] == 1 and second["folder"] != result["folder"]
    assert (
        Path(second["folder"]) / state.rows[0]["file"]
    ).read_bytes() == output.read_bytes()
    with pytest.raises(ValueError, match="Escolha uma biblioteca"):
        state.action("run", {"reuse": False, "online": False})


def test_saved_audio_source_changes(tmp_path, monkeypatch):
    state = app.State(playlist(), tmp_path)
    first = song(tmp_path / "first.wav")
    state.outputs[0] = first
    assert state.status()["available"] == {0: "WAV"}
    state.action("video", {"idx": 0, "url": "https://youtu.be/AbCdEFgH1_2"})
    assert not state.saved_audio()
    assert not state.status()["available"]
    with pytest.raises(ValueError):
        state.action("run", {"online": False})
    state.outputs[0] = first
    other = song(tmp_path / "other.wav", secs=2)
    monkeypatch.setattr(app, "choose", lambda kind: other)
    state.action("pick", {"kind": "file", "idx": 0})
    state.action("run", {"online": False})
    result = wait_for_export(state)
    assert result["ok"] == 1
    assert (
        Path(result["folder"]) / state.rows[0]["file"]
    ).read_bytes() == other.read_bytes()
    state.action("remove", {"idx": 0})
    state.outputs[0] = first
    first.unlink()
    assert not state.status()["available"]
    with pytest.raises(ValueError):
        state.action("run", {"online": False})


def test_saved_audio_and_selection(tmp_path):
    folder = tmp_path / "SetPort-DJ"
    folder.mkdir()
    pl = playlist(T, dict(T, title="Livre"))
    first = song(folder / "01 - Água, Léo - Luar (Léo Remix).wav")
    song(folder / "02 - Água, Léo - Livre.wav")
    state = app.State(pl, tmp_path, folder)
    assert state.status()["available"] == {0: "WAV", 1: "WAV"}
    assert len(state.action("peaks", {"idx": 0})["values"]) == 640
    with pytest.raises(ValueError):
        state.action("listen", {"idx": -1})
    with pytest.raises(ValueError):
        state.action("run", {"selected": []})
    with pytest.raises(ValueError):
        state.action("run", {"selected": [3]})
    srv = app.Server(("127.0.0.1", 0), state)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = "http://" + srv.host + state.action("listen", {"idx": 0})["url"]
        with ur.urlopen(ur.Request(url, headers={"Range": "bytes=100-160"})) as res:
            assert res.status == 206 and res.read() == first.read_bytes()[100:161]
            assert res.headers["Content-Type"] == "audio/wav"
        with pytest.raises(ue.HTTPError):
            ur.urlopen(url + "x")
        with pytest.raises(ue.HTTPError) as err:
            ur.urlopen(ur.Request(url, headers={"Range": "bytes=9999999-"}))
        assert err.value.code == 416
        state.action("run", {"selected": [1], "name": "Teste DJ", "mode": "mp3"})
        for _ in range(160):
            if not state.busy:
                break
            time.sleep(0.025)
        result = state.status()["result"]
        out = Path(result["folder"])
        assert out.name == "SetPort - Teste DJ" and result["ok"] == 1
        assert (
            len(list(out.glob("*.mp3"))) == 1
            and "Livre" in next(out.glob("*.mp3")).name
        )
        assert state.status()["available"][0] == "WAV"
        assert state.status()["rows"][1]["state"] == "ok"
        assert state.status()["rows"][0]["state"] == "wait"
        state.action("csv", {"body": "Artist,Title\nX,Y", "name": "Outro"})
        assert not state.status()["available"]
        with pytest.raises(ue.HTTPError):
            ur.urlopen(url)
    finally:
        srv.shutdown()
        srv.server_close()


def test_invalid_export_does_not_clear_results(tmp_path):
    state = app.State(playlist(), tmp_path)
    state.result = {"folder": "previous", "ok": 1}
    with pytest.raises(ValueError, match="Formato inválido"):
        state.action("run", {"mode": "unsupported"})
    assert state.result["folder"] == "previous" and not state.busy
