"""Local UI. The browser never supplies a filesystem location or an audio URL."""

import json
import os
import re
import secrets
import sys
import time
import urllib.parse as up
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Any

import setport as core

ROOT = Path(__file__).resolve().parent


def choose(kind):
    from tkinter import Tk, filedialog

    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        if kind == "file":
            result = filedialog.askopenfilename(
                parent=root,
                title="Vincular um arquivo à faixa",
                filetypes=[
                    ("Áudio", " ".join("*" + x for x in sorted(core.EXTENSIONS)))
                ],
            )
        else:
            result = filedialog.askdirectory(
                parent=root,
                title="Escolha a pasta de músicas"
                if kind == "library"
                else "Onde salvar o set?",
                mustexist=True,
            )
        return Path(result) if result else None
    finally:
        root.destroy()


class State:
    def __init__(self, sample, destination, archive=None):
        self.auth = core.Auth()
        self.key = secrets.token_urlsafe(32)
        self.last = time.monotonic()
        self.gate = Lock()
        self.control = Lock()
        self.stop = Event()
        self.busy = False
        self.destination = destination
        self.library: Path | None = None
        self.manual: dict[int, Path] = {}
        self.archive = archive
        self.sample = sample
        self.select(sample)

    def select(self, playlist):
        self.playlist = playlist
        self.sources: dict[int, Path] = {}
        self.outputs: dict[int, Path] = {}
        self.listen_key = ""
        self.listening: Path | None = None
        self.order: list[int] = []
        if (
            (playlist is self.sample or playlist.get("matched_sample"))
            and self.archive
            and self.archive.is_dir()
            and not self.archive.is_symlink()
        ):
            for i, t in enumerate(playlist["tracks"]):
                stem = f"{i + 1:02d} - " + core.safe(
                    ", ".join(t["artists"]) + " - " + t["title"]
                )
                path = self.archive / (stem + ".wav")
                if path.is_file() and not path.is_symlink():
                    self.sources[i] = path
        self.manual = {}
        self.videos: dict[int, str] = {}
        self.reset()

    def reset(self):
        self.rows: list[dict] = [
            {"state": "wait", "info": ""} for t in self.playlist["tracks"]
        ]
        self.result: dict = {}
        self.error = ""
        self.message = ""
        self.done = 0

    def saved_audio(self):
        paths = {i: p for i, p in self.sources.items() if i not in self.videos}
        paths.update(self.outputs)
        return {i: p for i, p in paths.items() if p.is_file() and not p.is_symlink()}

    def status(self):
        with self.gate:
            return {
                "playlist": self.playlist,
                "connected": self.auth.connected,
                "library": str(self.library or ""),
                "destination": str(self.destination),
                "manual": {i: p.name for i, p in self.manual.items()},
                "rows": self.rows.copy(),
                "order": self.order,
                "available": {
                    i: p.suffix[1:].upper()
                    for i, p in self.saved_audio().items()
                    if i not in self.manual
                },
                "archive": bool(self.sources),
                "videos": self.videos.copy(),
                "busy": self.busy,
                "message": self.message,
                "done": self.done,
                "result": self.result,
                "error": self.error,
                "sample": bool(self.sample["tracks"]),
                "sampleUrl": self.sample["url"],
                "linked": self.playlist is self.sample,
            }

    def progress(self, ev):
        with self.gate:
            if "idx" in ev:
                self.rows[self.order[ev["idx"]]] = ev["row"]
            self.message = ev["message"]
            self.done = ev["done"]

    def worker(self, data):
        try:
            pl = dict(
                self.playlist,
                tracks=[self.playlist["tracks"][i] for i in self.order],
                name=core.safe(data.get("name") or self.playlist["name"]),
            )
            paths = self.saved_audio() if data.get("reuse", True) else {}
            paths.update(self.manual)
            result = core.prepare(
                pl,
                self.destination,
                library=self.library,
                manual={j: paths[i] for j, i in enumerate(self.order) if i in paths},
                mode=data.get("mode", "wav"),
                lossless=bool(data.get("lossless")),
                online=data.get("online") is True,
                videos={
                    j: self.videos[i]
                    for j, i in enumerate(self.order)
                    if i in self.videos
                },
                fallback=data.get("fallback", True) is True,
                stop=self.stop,
                progress=self.progress,
            )
            with self.gate:
                for j, row in enumerate(result.pop("rows")):
                    i = self.order[j]
                    self.rows[i] = row
                    if row.get("file"):
                        self.outputs[i] = Path(result["folder"]) / row["file"]
                result["total"] = len(self.order)
                self.result = result
        except (PermissionError, OSError):
            self.error = "Não foi possível gravar. Confira o espaço livre, o tamanho do caminho e as permissões da pasta."
        except Exception:  # noqa: BLE001 - end the worker without exposing paths or credentials
            self.error = (
                "O preparo foi interrompido. Confira os arquivos e tente outra pasta."
            )
        finally:
            with self.gate:
                self.busy = False
                self.last = time.monotonic()

    def action(self, action, data):
        self.last = time.monotonic()
        if action == "ping":
            return {"ok": True, "connected": self.auth.connected}
        if action == "state":
            return self.status()
        if action in ("listen", "peaks"):
            with self.gate:
                idx = int(data["idx"])
                path = self.outputs.get(idx) or self.manual.get(idx)
                if idx not in self.videos:
                    path = path or self.sources.get(idx)
                if (
                    not path
                    or not path.is_file()
                    or path.is_symlink()
                    or path.suffix.lower() not in AUDIO_TYPES
                ):
                    raise ValueError(
                        "Áudio indisponível. Exporte a faixa ou escolha um arquivo."
                    )
                if action == "listen":
                    self.listen_key = secrets.token_urlsafe(24)
                    self.listening = path
                    return {"url": "/listen/" + self.listen_key}
            return {"values": peaks(path)}
        if action == "cancel":
            self.stop.set()
            return {"ok": True}
        if not self.control.acquire(False):
            raise ValueError("Aguarde a conclusão da outra operação.")
        try:
            if self.busy:
                raise ValueError("Aguarde ou pare o preparo em andamento.")
            if action == "login":
                return {"url": self.auth.start(data["client"])}
            if action == "logout":
                self.auth.clear()
                if self.playlist is not self.sample and self.playlist["url"]:
                    self.select(self.sample)
            elif action == "public":
                playlist = core.public_playlist(data["url"])
                if self.sample.get("url") and core.playlist_id(
                    self.sample["url"]
                ) == core.playlist_id(data["url"]):
                    cached = {
                        t.get("url", "").split("?")[0]: t for t in self.sample["tracks"]
                    }
                    for track in playlist["tracks"]:
                        old = cached.get(track["url"]) if track["url"] else None
                        if old:
                            for field in ("cover", "bpm", "youtube"):
                                if field in old:
                                    track[field] = old[field]
                    playlist["matched_sample"] = True
                    playlist["own"] = self.sample.get("own", False) and all(
                        t["url"] and t["url"] in cached for t in playlist["tracks"]
                    )
                self.select(playlist)
            elif action == "spotify":
                self.select(core.spotify(data["url"], self.auth.token()))
            elif action == "sample":
                self.select(self.sample)
            elif action == "csv":
                self.select(core.csv_list(data["body"], data["name"]))
            elif action == "video":
                idx = int(data["idx"])
                if (
                    not self.playlist.get("own")
                    or not 0 <= idx < len(self.rows)
                    or self.playlist["tracks"][idx].get("skip")
                ):
                    raise ValueError("Faixa inválida.")
                value = data["url"].strip()
                if value:
                    self.videos[idx] = core.yt.video_id(value)
                    self.manual.pop(idx, None)
                else:
                    self.videos.pop(idx, None)
                self.outputs.pop(idx, None)
                self.rows[idx] = {"state": "wait", "info": ""}
            elif action == "pick":
                kind = data["kind"]
                if kind not in ("file", "library", "destination"):
                    raise ValueError("Opção inválida.")
                idx = int(data.get("idx", 0))
                if kind == "file" and not 0 <= idx < len(self.rows):
                    raise ValueError("Faixa inválida.")
                path = choose(kind)
                if path:
                    if kind == "file":
                        if path.suffix.lower() not in core.EXTENSIONS:
                            raise ValueError("Escolha um arquivo de áudio.")
                        self.videos.pop(idx, None)
                        self.manual[idx] = path
                        self.outputs.pop(idx, None)
                        self.rows[idx] = {"state": "wait", "info": ""}
                    elif kind == "library":
                        self.library = path
                    else:
                        self.destination = path
            elif action == "remove":
                if "idx" in data:
                    idx = int(data["idx"])
                    if idx not in self.manual:
                        raise ValueError("Arquivo não vinculado.")
                    self.manual.pop(idx)
                    self.outputs.pop(idx, None)
                    self.rows[idx] = {"state": "wait", "info": ""}
                else:
                    self.library = None
            elif action == "archive" and self.sources:
                os.startfile(self.archive)
                return {"ok": True}
            elif action == "open":
                if not self.result:
                    raise ValueError("Ainda não há uma pasta pronta.")
                os.startfile(self.result["folder"])
                return {"ok": True}
            elif action == "run":
                if not self.rows:
                    raise ValueError("Importe uma playlist primeiro.")
                if data.get("mode", "wav") not in ("wav", "mp3", "original"):
                    raise ValueError("Formato inválido.")
                selected = data.get("selected", list(range(len(self.rows))))
                if (
                    not isinstance(selected, list)
                    or not selected
                    or not all(
                        type(i) is int and 0 <= i < len(self.rows) for i in selected
                    )
                ):
                    raise ValueError("Selecione pelo menos uma faixa da playlist.")
                if not (
                    (
                        data.get("reuse", True)
                        and set(selected).intersection(self.saved_audio())
                    )
                    or self.library
                    or self.manual
                    or (data.get("online") and self.playlist.get("own"))
                ):
                    raise ValueError(
                        "Escolha uma biblioteca, vincule um arquivo ou ative o YouTube."
                    )
                self.stop.clear()
                self.order = sorted(set(selected))
                old = self.rows
                self.reset()
                for i in self.order:
                    old[i] = self.rows[i]
                self.rows = old
                self.busy = True
                Thread(target=self.worker, args=(data,), daemon=True).start()
            else:
                raise ValueError("Operação inválida.")
            return self.status()
        finally:
            self.control.release()


AUDIO_TYPES = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
    ".m4a": "audio/mp4",
    ".opus": "audio/ogg",
    ".wave": "audio/wav",
    ".oga": "audio/ogg",
}


def peaks(path):
    """Read bounded blocks of the real file, never a browser-provided path."""
    from array import array

    import soundfile as sf

    try:
        values = []
        with sf.SoundFile(str(path)) as f:
            if not f.frames or f.channels not in (1, 2):
                return []
            for i in range(640):
                f.seek(i * f.frames // 640)
                samples = array(
                    "h",
                    bytes(
                        f.buffer_read(min(1024, max(1, f.frames // 640)), dtype="int16")
                    ),
                )
                values.append(
                    round((sum(v * v for v in samples) / max(1, len(samples))) ** 0.5)
                )
        return values
    except (RuntimeError, OSError, ValueError):
        return []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, content, mime="application/json"):
        body = (
            content
            if isinstance(content, bytes)
            else json.dumps(content, ensure_ascii=False).encode("utf-8")
        )
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' https://i.scdn.co https://image-cdn-ak.spotifycdn.com https://image-cdn-fa.spotifycdn.com; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'none'; style-src 'self' 'unsafe-inline'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    @property
    def service(self) -> Any:
        return self.server

    def stream(self, key):
        state = self.service.state
        with state.gate:
            path = state.listening
            if not path or not secrets.compare_digest(
                state.listen_key.encode(), key.encode()
            ):
                return self.send(404, {})
        try:
            if path.is_symlink():
                return self.send(404, {})
            source = path.open("rb")
        except OSError:
            return self.send(404, {})
        with source:
            size = os.fstat(source.fileno()).st_size
            partial = self.headers.get("Range")
            start, end = 0, size - 1
            if partial:
                match = re.fullmatch(r"bytes=([0-9]{1,15})-([0-9]{0,15})", partial)
                if not match:
                    return self.send(416, {})
                start = int(match[1])
                end = min(end, int(match[2] or end))
            if start > end:
                return self.send(416, {})
            self.send_response(206 if partial else 200)
            if partial:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Type", AUDIO_TYPES[path.suffix.lower()])
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            try:
                source.seek(start)
                while source.tell() <= end:
                    chunk = source.read(min(131072, end - source.tell() + 1))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            except OSError:
                pass

    def do_GET(self):
        if self.headers.get("Host") != self.service.host:
            return self.send(403, {})
        parsed = up.urlsplit(self.path)
        if parsed.path.startswith("/listen/"):
            return self.stream(parsed.path[8:])
        if parsed.path == "/callback":
            args = up.parse_qs(parsed.query)
            try:
                with self.service.state.control:
                    self.service.state.auth.finish(
                        args.get("state", [""])[0], args.get("code", [""])[0]
                    )
            except (ValueError, KeyError, TypeError):
                return self.send(
                    400,
                    "Login não concluído. Volte à aba do SetPort e tente novamente.".encode(),
                    "text/plain",
                )
            return self.send(
                200,
                b"Spotify conectado. Feche esta aba e volte ao SetPort.",
                "text/plain",
            )
        paths = {
            "/": ("index.html", "text/html"),
            "/dmsans.woff2": ("dmsans.woff2", "font/woff2"),
            "/sleeve.svg": ("sleeve.svg", "image/svg+xml"),
            "/player.js": ("player.js", "text/javascript"),
            "/style.css": ("style.css", "text/css"),
            "/ui.js": ("ui.js", "text/javascript"),
            "/icon.svg": ("icon.svg", "image/svg+xml"),
        }
        paths["/spotify.svg"] = ("spotify.svg", "image/svg+xml")
        if parsed.path not in paths:
            return self.send(404, {})
        name, mime = paths[parsed.path]
        self.send(200, (ROOT / name).read_bytes(), mime)

    def do_POST(self):
        state = self.service.state
        if (
            self.path != "/api"
            or self.headers.get("Host") != self.service.host
            or self.headers.get("Origin") != "http://" + self.service.host
            or not secrets.compare_digest(
                self.headers.get("X-SetPort", "").encode(), state.key.encode()
            )
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send(
                403, {"error": "Sessão inválida. Abra o SetPort pelo executável."}
            )
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n <= 0 or n > 12 * 1024 * 1024:
                raise ValueError("Arquivo vazio ou grande demais.")
            data = json.loads(self.rfile.read(n))
            result = state.action(data["action"], data)
        except ValueError as exc:
            return self.send(400, {"error": str(exc)})
        except Exception:  # noqa: BLE001 - contain malformed requests at the HTTP boundary
            return self.send(
                400,
                {
                    "error": "Não foi possível concluir a operação. Confira os dados e tente de novo."
                },
            )
        self.send(200, result)


class Server(ThreadingHTTPServer):
    allow_reuse_address = False

    def __init__(self, addr, state):
        self.state = state
        super().__init__(addr, Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.timeout = 1

    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(12)
        return sock, addr


def self_test():
    """Exercise resources, local network binding and the bundled codec without a browser."""
    import tempfile
    import tkinter
    import wave

    import soundfile

    if not tkinter.Tcl().eval("info patchlevel"):
        return 2
    for file in (
        "player.js",
        "sleeve.svg",
        "dmsans.woff2",
        "index.html",
        "ui.js",
        "style.css",
        "spotify.svg",
        "icon.svg",
    ):
        if not (ROOT / file).is_file():
            return 3
    if (ROOT / "playlist.json").exists():
        snapshot = json.loads((ROOT / "playlist.json").read_text(encoding="utf-8"))
        if not snapshot["tracks"]:
            return 4
    with tempfile.TemporaryDirectory() as root:
        folder = Path(root)
        with soundfile.SoundFile(
            str(folder / "A - B.flac"),
            "w",
            samplerate=44100,
            channels=2,
            subtype="PCM_24",
        ) as writer:
            writer.buffer_write(bytes(8 * 44100), dtype="int32")
        from yt_dlp import YoutubeDL

        with YoutubeDL({**core.yt.settings(), "extract_flat": True}) as downloader:
            if not downloader.get_info_extractor("Youtube"):
                return 7
        converted = core.yt.to_wav(
            folder / "A - B.flac", folder / "checked.wav", Event()
        )
        if soundfile.info(str(converted)).frames != 44100:
            return 8
        mp3 = core.yt.to_mp3(converted, folder / "checked.mp3", Event())
        if soundfile.info(str(mp3)).format != "MP3":
            return 9
        state = State(core.csv_list("Artist,Title\nA,B"), folder)
        with Server(("127.0.0.1", 0), state):
            result = core.prepare(state.playlist, folder, library=folder)
            if result["ok"] != 1:
                return 5
            with wave.open(str(next(Path(result["folder"]).glob("*.wav")))) as w:
                return 0 if w.getsampwidth() == 3 and w.getnframes() == 44100 else 6


def main():
    if "--verificar" in sys.argv:
        raise SystemExit(self_test())
    sample_file = ROOT / "playlist.json"
    sample = (
        json.loads(sample_file.read_text(encoding="utf-8"))
        if sample_file.exists()
        else {"name": "Sua playlist", "tracks": [], "url": ""}
    )
    sample["own"] = True
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else ROOT
    state = State(sample, Path.home() / "Music" / "SetPort", base / "SetPort-DJ")
    try:
        server = Server(("127.0.0.1", core.PORT), state)
    except OSError:
        from tkinter import messagebox

        messagebox.showinfo(
            "SetPort",
            "O SetPort já pode estar aberto no navegador. A porta local 8765 está em uso. Se você já fechou a aba, aguarde até 90 segundos e tente de novo.",
        )
        return
    with server:
        href = core.HOME + "/#" + state.key
        if "--local-test" in sys.argv and not getattr(sys, "frozen", False):
            print(href, flush=True)
        else:
            webbrowser.open(href)
        while (
            state.busy or state.control.locked() or time.monotonic() - state.last < 90
        ):
            server.handle_request()


if __name__ == "__main__":
    main()
