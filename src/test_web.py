"""Website acceptance: real uploads, codecs, session cookies and ZIP downloads."""

import http.cookiejar
import io
import json
import re
import threading
import time
import urllib.error as ue
import urllib.parse as up
import urllib.request as ur
import zipfile

import pytest
from playwright.sync_api import expect, sync_playwright

import web
from test_setport import song


@pytest.fixture
def site(tmp_path):
    server = web.WebServer(("127.0.0.1", 0), "http://127.0.0.1", tmp_path / "sessions")
    server.origin = "http://127.0.0.1:" + str(server.server_port)
    server.host = "127.0.0.1:" + str(server.server_port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


class Client:
    def __init__(self, site):
        self.site = site
        self.opener = ur.build_opener(
            ur.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        with self.opener.open(site.origin) as res:
            assert "HttpOnly" in res.headers["Set-Cookie"]
            assert b"/session.js" in res.read()
        script = self.opener.open(site.origin + "/session.js").read().decode()
        self.key = re.search(r"setItem\('access',\s*\"([^\"]+)\"", script)[1]

    def post(self, action, **data):
        return json.load(
            self.opener.open(
                ur.Request(
                    self.site.origin + "/api",
                    json.dumps({"action": action, **data}).encode(),
                    headers={
                        "Origin": self.site.origin,
                        "X-SetPort": self.key,
                        "Content-Type": "application/json",
                    },
                )
            )
        )

    def upload(self, file, kind="library", idx=-1):
        query = up.urlencode({"kind": kind, "idx": idx, "name": file.name})
        return json.load(
            self.opener.open(
                ur.Request(
                    self.site.origin + "/upload?" + query,
                    file.read_bytes(),
                    headers={"Origin": self.site.origin, "X-SetPort": self.key},
                )
            )
        )

    def finish(self):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            state = self.post("state")
            if not state["busy"]:
                assert not state["error"]
                return state
            time.sleep(0.03)
        pytest.fail("Export timed out")


def test_web_real_audio_and_zip(site, tmp_path):
    client = Client(site)
    client.post(
        "csv",
        body="Title;Artist;Duration (ms)\nFirst;Jazz Quartet;1000\nSecond;Jazz Quartet;1000",
        name="Jazz",
    )
    client.upload(song(tmp_path / "Jazz Quartet - First.flac", "FLAC"))
    client.upload(song(tmp_path / "Jazz Quartet - Second.wav"))
    client.post("run", online=False, mode="mp3")
    state = client.finish()
    assert state["result"]["ok"] == 2 and state["web"]
    assert str(site.root) not in json.dumps(state)
    assert client.post("open")["download"] == "/download"
    with client.opener.open(site.origin + "/download") as res:
        assert res.headers["Content-Type"] == "application/zip"
        with zipfile.ZipFile(io.BytesIO(res.read())) as archive:
            names = archive.namelist()
            assert len([n for n in names if n.endswith(".mp3")]) == 2
            assert "Set.m3u8" in names and "Faixas.csv" in names
            assert b"01 - Jazz Quartet - First.mp3" in archive.read("Set.m3u8")
            assert all("/" not in name and "\\" not in name for name in names)
    audio = client.post("listen", idx=0)["url"]
    assert client.opener.open(site.origin + audio).status == 200
    stranger = Client(site)
    assert not stranger.post("state")["playlist"]["tracks"]
    for path in ("/download", audio):
        with pytest.raises(ue.HTTPError) as err:
            stranger.opener.open(site.origin + path)
        assert err.value.code == 404
    with pytest.raises(ue.HTTPError) as err:
        client.opener.open(
            ur.Request(
                site.origin + "/api",
                b'{"action":"state"}',
                headers={
                    "Origin": "https://other.example",
                    "X-SetPort": client.key,
                    "Content-Type": "application/json",
                },
            )
        )
    assert err.value.code == 403


def test_web_upload_and_expiry(site, tmp_path, monkeypatch):
    client = Client(site)
    client.post("csv", body="Title,Artist\nSong,Artist", name="Set")
    send = web.WebHandler.send
    upload_lock_states = []

    def observe_send(handler, status, content, mime="application/json"):
        if handler.path.startswith("/upload?"):
            upload_lock_states.append((status, handler.web_state.control.locked()))
        return send(handler, status, content, mime)

    monkeypatch.setattr(web.WebHandler, "send", observe_send)
    bad = tmp_path / "bad.wav"
    bad.write_bytes(b"not audio")
    with pytest.raises(ue.HTTPError):
        client.upload(bad)
    assert not list((next(iter(site.sessions.values())).uploads).iterdir())
    source = song(tmp_path / "source.wav")
    state = client.upload(source, kind="file", idx=0)
    assert state["manual"]["0"] == source.name
    for action in ("pick", "archive"):
        with pytest.raises(ue.HTTPError):
            client.post(action, kind="destination")
    with pytest.raises(ue.HTTPError):
        client.upload(source, kind="file", idx=900)
    assert upload_lock_states == [(400, False), (200, False), (400, False)]
    assert (
        client.post("login", client="a" * 32)["url"].find(
            up.quote(site.origin + "/callback", safe="")
        )
        >= 0
    )
    client.post("logout")
    monkeypatch.setattr(web, "SESSION_TTL", -1)
    with pytest.raises(ue.HTTPError) as err:
        client.post("state")
    assert err.value.code == 401
    assert not list(site.root.iterdir())


PLAYLISTS = [
    (
        "Jazz de manhã",
        "Title,Artist,Duration (ms),BPM\nBlue Morning,Quartet A,1000,92\nNight Train,Quartet B,1000,110",
        [("Quartet A", "Blue Morning"), ("Quartet B", "Night Train")],
    ),
    (
        "House — verão",
        "\ufeffTítulo;Artista;Duração (ms);BPM\nMaré de sábado;DJ Açúcar;1000;124\nÀs seis;Linha 20;1000;128",
        [("DJ Açúcar", "Maré de sábado"), ("Linha 20", "Às seis")],
    ),
    (
        "Rock em TSV",
        "Track Name\tArtist Name(s)\tDuration (ms)\nA New Day\tBand Five\t1000",
        [("Band Five", "A New Day")],
    ),
]


@pytest.mark.parametrize("name,body,tracks", PLAYLISTS)
def test_website_different_playlists(site, tmp_path, name, body, tracks):
    files = [
        song(tmp_path / (artist + " - " + title + ".wav")) for artist, title in tracks
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(accept_downloads=True, reduced_motion="reduce")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(site.origin)
        expect(page.locator("#run")).to_be_disabled()
        page.locator("#csv").set_input_files(
            {"name": name + ".csv", "mimeType": "text/csv", "buffer": body.encode()}
        )
        expect(page.locator("#rows .trow")).to_have_count(len(tracks))
        page.locator("#online").uncheck()
        with page.expect_file_chooser() as chooser:
            page.locator("#library").click()
        chooser.value.set_files(files)
        expect(page.locator("#libPath")).to_contain_text("Arquivos enviados")
        page.locator("#mp3").click()
        page.locator("#run").click()
        expect(page.locator("#resTitle")).to_contain_text(
            f"{len(tracks)} de {len(tracks)} salvas", timeout=10000
        )
        expect(page.locator("#open")).to_contain_text("Baixar set ZIP")
        with page.expect_download() as download:
            page.locator("#open").click()
        with zipfile.ZipFile(download.value.path()) as archive:
            assert len([n for n in archive.namelist() if n.endswith(".mp3")]) == len(
                tracks
            )
        expect(page.locator("#destination")).to_be_disabled()
        page.locator("#guide").click()
        expect(page.locator("#dialogBody")).not_to_contain_text("servidor local para")
        page.keyboard.press("Escape")
        page.locator("#query").fill(tracks[0][1])
        expect(page.locator("#rows .trow")).to_have_count(1)
        assert not errors
        browser.close()
