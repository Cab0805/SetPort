"""Browser acceptance against the loopback app. Native file selection uses test folders."""

import json
import re
import threading
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

import app
from test_setport import playlist, song


def test_browser(tmp_path, monkeypatch):
    evidence = Path("evidence")
    evidence.mkdir(exist_ok=True)
    snapshot = Path("../playlist.json")
    pl = (
        json.loads(snapshot.read_text(encoding="utf-8"))
        if snapshot.exists()
        else playlist()
    )
    pl["own"] = True
    state = app.State(pl, tmp_path)
    lib = tmp_path / "Acervo"
    lib.mkdir()
    source = song(lib / "Agua - Luar.flac", "FLAC", "PCM_24")
    monkeypatch.setattr(app, "choose", lambda kind: source if kind == "file" else lib)
    srv = app.Server(("127.0.0.1", 0), state)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as play:
            b = play.chromium.launch()
            page = b.new_page(
                viewport={"width": 1440, "height": 900}, reduced_motion="reduce"
            )
            page.set_default_timeout(3500)
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto("http://" + srv.host + "/#" + state.key)
            page.locator("#enter").click()
            expect(page.locator("#rows .trow")).to_have_count(len(pl["tracks"]))
            assert page.locator("#name").inner_text() == (
                "Set 01" if not re.search(r"\w", pl["name"]) else pl["name"]
            )
            expect(page.locator("#rename")).to_be_visible(timeout=800)

            def snap(name):
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
                page.evaluate("document.fonts.ready")
                page.screenshot(path=str(evidence / (name + ".png")))

            snap("wide")
            page.locator("#rename").click()
            page.locator("#setName").fill(
                "Set de teste com um título comprido para a janela"
            )
            page.locator("#setName").press("Enter")
            expect(page.locator("#name")).to_contain_text("Set de teste")
            page.locator("#select").click()
            expect(page.locator("#run")).to_be_disabled()
            page.locator("#rows input").first.check()
            expect(page.locator("#total")).to_contain_text("1 faixa")
            page.locator("#clearSelection").click()
            page.locator("[data-sort=bpm]").click()
            page.locator("[data-sort=pos]").click()
            page.reload()
            expect(page.locator("#rename")).to_be_visible()
            page.locator("#add").press("Enter")
            expect(page.locator("#url")).to_be_focused()
            assert (
                page.locator("#url").evaluate("e=>getComputedStyle(e).outlineWidth")
                != "0px"
            )
            page.locator("#guide").click()
            expect(page.locator("#modal")).to_be_visible()
            page.keyboard.press("Escape")
            page.locator("#url").fill("wrong")
            page.locator("#import").click()
            expect(page.locator("#notice")).to_contain_text("válido")
            snap("error")
            page.locator("#connect").click()
            expect(page.locator("#client")).to_be_visible()
            page.locator("#authorize").click()
            expect(page.locator("#loginFeedback")).to_contain_text("32")
            snap("permission")
            page.keyboard.press("Escape")
            page.locator("#query").fill("naoexiste123456")
            expect(page.locator(".empty")).to_be_visible()
            snap("empty")
            page.locator("#query").fill("")
            expect(page.locator("#online")).to_be_checked()
            expect(page.locator("#fallback")).to_be_checked(timeout=900)
            page.locator("#mobileExport").click()
            expect(page.locator("#fallbackLabel")).to_contain_text("MP3", timeout=900)
            page.locator("#mp3").click()
            expect(page.locator("#fallbackLabel")).to_be_hidden()
            expect(page.locator("#formatNote")).to_contain_text("320")
            expect(page.locator("#mp3")).to_have_attribute("aria-pressed", "true")
            page.locator("#wav").click()
            page.keyboard.press("Escape")
            page.locator("#add").click()
            page.locator("#url").fill("")
            page.keyboard.press("Escape")
            expect(page.locator("#notice")).to_be_hidden()
            page.evaluate("window.scrollTo(0,0)")
            page.set_viewport_size({"width": 390, "height": 844})
            snap("narrow")
            page.locator("#mobileExport").click()
            expect(page.locator("#run")).to_be_in_viewport()
            snap("mobile-options")
            page.keyboard.press("Escape")
            page.locator("#rows .track").first.scroll_into_view_if_needed()
            snap("mobile-table")
            page.locator(".actions button").first.click()
            page.locator("#chooseVideo").click()
            expect(page.locator("#dialogBody")).to_contain_text("YouTube")
            page.locator("#videoUrl").fill("https://invalid.example/test")
            page.locator("#selectVideo").click()
            expect(page.locator("#videoError")).to_contain_text("YouTube")
            snap("video")
            page.locator("#videoUrl").fill("https://youtu.be/AbCdEFgH1_2")
            page.locator("#selectVideo").click()
            expect(page.locator("#rows")).to_contain_text("Vídeo escolhido")
            page.set_viewport_size({"width": 1440, "height": 900})
            page.locator("#csv").set_input_files(
                {
                    "name": "Minha lista.csv",
                    "mimeType": "text/csv",
                    "buffer": "Artista;Título\nÁgua;Luar\nDavi;Falta".encode(),
                }
            )
            expect(page.locator("#rows .trow")).to_have_count(2)
            page.locator("#mobileExport").click()
            page.locator("#online").uncheck()
            page.locator("#library").click()
            expect(page.locator("#libPath")).to_contain_text("Acervo")
            origin = app.core.prepare

            def slow(*args, **kwargs):
                time.sleep(0.4)
                return origin(*args, **kwargs)

            monkeypatch.setattr(app.core, "prepare", slow)
            interrupted = []

            def intermittent(route):
                if (
                    route.request.post_data_json.get("action") == "state"
                    and not interrupted
                ):
                    interrupted.append(True)
                    route.abort()
                else:
                    route.continue_()

            page.route("**/api", intermittent)
            page.locator("#run").click()
            expect(page.locator("#run")).to_contain_text("Parar")
            snap("loading")
            expect(page.locator("#resTitle")).to_contain_text("1 de 2 salvas")
            assert interrupted == [True]
            page.unroute("**/api", intermittent)
            snap("partial")
            page.keyboard.press("Escape")
            page.locator("[data-filter=todo]").click()
            expect(page.locator("#rows .trow")).to_have_count(1)
            page.locator(".actions button").first.click()
            page.locator("#attach").click()
            expect(page.locator("#rows")).to_contain_text("Vinculado")
            page.locator("[data-filter=all]").click()
            page.locator("#mobileExport").click()
            page.locator("#run").click()
            expect(page.locator("#resTitle")).to_contain_text("2 de 2 salvas")
            snap("success")
            page.keyboard.press("Escape")
            page.locator("#play").click()
            page.wait_for_function(
                "()=>document.querySelector('#audio').currentTime>0", timeout=4500
            )
            page.locator("#play").click()
            page.locator("#next").click()
            expect(page.locator("#song")).to_have_text("Falta")
            page.locator("#seek").press("Home")
            page.locator("#mute").click()
            expect(page.locator("#mute")).to_have_attribute(
                "aria-label", "Ativar áudio"
            )
            assert len(list(Path(state.result["folder"]).glob("*.wav"))) == 2
            page.locator("#mobileExport").click()
            expect(page.locator("#reuseLabel")).to_be_visible()
            page.locator("#removeLib").click()
            expect(page.locator("#libPath")).to_be_hidden()
            page.locator("#mp3").click()
            page.locator("#run").click()
            expect(page.locator("#run")).to_contain_text("Parar")
            expect(page.locator("#resTitle")).to_contain_text("2 de 2 salvas")
            assert len(list(Path(state.result["folder"]).glob("*.mp3"))) == 2
            snap("mp3")
            page.keyboard.press("Escape")
            page.locator("#restore").click()
            expect(page.locator("#rows .trow")).to_have_count(len(pl["tracks"]))
            assert errors == []
            b.close()
    finally:
        srv.shutdown()
        srv.server_close()


def test_automatic_youtube_and_export_failure(tmp_path, monkeypatch):
    from test_setport import T
    from test_youtube import VIDEO

    yt = app.core.yt
    searches = []

    def search(track):
        searches.append(track["title"])
        return [VIDEO]

    def fetch(key, temp, kind, stop, update):
        return song(temp / "audio.wav"), VIDEO

    monkeypatch.setattr(yt, "search", search)
    monkeypatch.setattr(yt, "fetch", fetch)
    state = app.State(
        {"name": "Sua playlist", "tracks": [], "url": "", "own": True}, tmp_path
    )
    srv = app.Server(("127.0.0.1", 0), state)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as play:
            browser = play.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto("http://" + srv.host + "/#" + state.key)
            page.locator("#enter").click()
            expect(page.locator(".getting-started li")).to_have_count(3)
            expect(page.locator("#run")).to_be_disabled()
            for width in (320, 390, 768, 1024, 1440):
                page.set_viewport_size({"width": width, "height": 900})
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
            page.screenshot(path="evidence/first-run.png")
            page.locator("#csv").set_input_files(
                {
                    "name": "Meu set.csv",
                    "mimeType": "text/csv",
                    "buffer": (
                        "Título;Artista;Duração (ms)\n" + T["title"] + ";Água;1000"
                    ).encode(),
                }
            )
            expect(page.locator("#rows .trow")).to_have_count(1)
            expect(page.locator("#online")).to_be_checked()
            expect(page.locator("#searchHelp")).to_contain_text(
                "Não é preciso colar links"
            )
            page.locator("#mobileExport").click()
            page.locator("#run").click()
            expect(page.locator("#resTitle")).to_contain_text("1 de 1 salvas")
            assert searches == [T["title"]]
            expect(page.locator("#rows .source")).to_contain_text("YouTube")
            page.screenshot(path="evidence/youtube-auto.png")

            def fail(*args, **kwargs):
                raise PermissionError("No write access")

            monkeypatch.setattr(app.core, "prepare", fail)
            page.locator("#run").click()
            expect(page.locator("#resTitle")).to_contain_text(
                "Não foi possível exportar"
            )
            expect(page.locator("#detail")).to_contain_text("permissões")
            page.locator("#notice").click()
            expect(page.locator("#detail")).to_be_visible()
            expect(page.locator("#run")).to_be_enabled()
            expect(page.locator("#open")).to_be_hidden()
            page.screenshot(path="evidence/export-error.png")
            assert not errors
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()
