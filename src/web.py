"""Browser website: isolated sessions, uploaded audio and downloadable sets.

Run behind an HTTPS reverse proxy with SETPORT_ORIGIN set to the exact public URL.
No client request can select a server filesystem path.
"""

import json
import os
import secrets
import shutil
import tempfile
import time
import urllib.parse as up
import zipfile
from http.cookies import CookieError, SimpleCookie
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread
from types import SimpleNamespace

import app
import setport as core

MAX_UPLOAD = 50 * 1024 * 1024
SESSION_QUOTA = 256 * 1024 * 1024
SESSION_TTL = 3 * 3600
MAX_SESSIONS = 16


class WebState(app.State):
    def __init__(self, folder, origin):
        self.folder = folder
        self.uploads = folder / "uploads"
        self.uploads.mkdir()
        self.uploaded = 0
        super().__init__(
            {"name": "Sua playlist", "tracks": [], "url": "", "own": True},
            folder / "sets",
        )
        self.auth = core.Auth(redirect=origin + "/callback")

    def status(self):
        state = super().status()
        state["web"] = True
        state["destination"] = "Downloads / SetPort"
        state["library"] = "Arquivos enviados nesta sessão" if self.library else ""
        state["result"] = dict(state["result"])
        if state["result"].get("folder"):
            state["result"]["folder"] = Path(state["result"]["folder"]).name
        return state

    def action(self, action, data):
        if action in {"pick", "archive"}:
            raise ValueError("Envie os arquivos pelo navegador.")
        if action == "open":
            if self.busy or not self.result.get("folder"):
                raise ValueError("Aguarde a exportação terminar.")
            return {"download": "/download"}
        return super().action(action, data)


class WebServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, addr, origin, root):
        parsed = up.urlsplit(origin)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or parsed.username
        ):
            raise ValueError(
                "SETPORT_ORIGIN precisa ser a origem pública do site, sem caminho."
            )
        self.origin = origin.rstrip("/")
        self.host = parsed.netloc
        self.secure = parsed.scheme == "https"
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.sessions = {}
        self.session_lock = Lock()
        super().__init__(addr, WebHandler)

    def session(self, sid, create=False):
        with self.session_lock:
            now = time.monotonic()
            expired = [
                key
                for key, state in self.sessions.items()
                if not state.busy
                and not state.control.locked()
                and now - state.last > SESSION_TTL
            ]
            for key in expired:
                old = self.sessions.pop(key)
                shutil.rmtree(old.folder, ignore_errors=True)
            if sid in self.sessions:
                state = self.sessions[sid]
                state.last = now
                return sid, state
            if not create:
                return "", None
            if len(self.sessions) >= MAX_SESSIONS:
                raise ValueError(
                    "O site está ocupado. Tente novamente em alguns minutos."
                )
            sid = secrets.token_urlsafe(32)
            folder = Path(tempfile.mkdtemp(prefix="session-", dir=self.root))
            state = WebState(folder, self.origin)
            self.sessions[sid] = state
            return sid, state

    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(60)
        return sock, addr


class WebHandler(app.Handler):
    server: WebServer

    @property
    def service(self):
        return SimpleNamespace(host=self.server.host, state=self.web_state)

    def send(self, status, content, mime="application/json"):
        # app.Handler owns the common CSP, cache and content-type headers.
        return super().send(status, content, mime)

    def end_headers(self):
        if getattr(self, "new_cookie", ""):
            secure = "; Secure" if self.server.secure else ""
            self.send_header(
                "Set-Cookie",
                f"setport={self.new_cookie}; Path=/; HttpOnly; SameSite=Lax; Max-Age={SESSION_TTL}{secure}",
            )
        super().end_headers()

    def authorize(self, create=False):
        if self.headers.get("Host") != self.server.host:
            self.send(403, {"error": "Origem inválida."})
            return False
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            self.send(400, {"error": "Cookie inválido."})
            return False
        sid = cookie["setport"].value if "setport" in cookie else ""
        try:
            actual, self.web_state = self.server.session(sid, create=create)
        except ValueError as exc:
            self.send(503, {"error": str(exc)})
            return False
        if not self.web_state:
            self.send(
                401, {"error": "Sessão expirada. Atualize a página para continuar."}
            )
            return False
        if actual != sid:
            self.new_cookie = actual
        return True

    def do_GET(self):
        parsed = up.urlsplit(self.path)
        if not self.authorize(create=parsed.path == "/"):
            return
        if parsed.path == "/":
            html = (app.ROOT / "index.html").read_text(encoding="utf-8")
            html = html.replace(
                '<script src="/ui.js" defer>',
                '<script src="/session.js"></script><script src="/ui.js" defer>',
            )
            html = html.replace(
                "http://127.0.0.1:8765/callback", self.server.origin + "/callback"
            )
            html = html.replace(
                "Abra o SetPort pelo executável", "Atualize a página do SetPort"
            )
            html = html.replace(
                "Escolha a pasta e o formato.", "Escolha o formato e baixe o ZIP."
            ).replace(
                "uma lista M3U8 e um relatório CSV.",
                "uma lista M3U8 e um relatório CSV, reunidos em um ZIP.",
            )
            html = html.replace(
                "Feche a aba para encerrar o app. O servidor local para após 90 segundos sem atividade e com o\n        processamento concluído.",
                "Os arquivos desta sessão ficam temporariamente no servidor. Baixe o ZIP antes de sair. Sessões inativas são removidas após três horas.",
            )
            return self.send(200, html.encode(), "text/html")
        if parsed.path == "/session.js":
            config = {"origin": self.server.origin, "uploadLimit": MAX_UPLOAD}
            js = (
                "window.SETPORT_WEB="
                + json.dumps(config)
                + ";sessionStorage.setItem('access',"
                + json.dumps(self.web_state.key)
                + ");"
            )
            return self.send(200, js.encode(), "text/javascript")
        if parsed.path == "/download":
            return self.download()
        return super().do_GET()

    def do_POST(self):
        if not self.authorize():
            return
        if self.headers.get(
            "Origin"
        ) != self.server.origin or not secrets.compare_digest(
            self.headers.get("X-SetPort", ""), self.web_state.key
        ):
            return self.send(403, {"error": "Sessão inválida. Atualize a página."})
        if up.urlsplit(self.path).path == "/upload":
            return self.upload()
        # Reuse the action API while retaining the actual HTTPS origin check above.
        if self.server.secure:
            self.headers.replace_header("Origin", "http://" + self.server.host)
        return super().do_POST()

    def upload(self):
        state = self.web_state
        if not state.control.acquire(False):
            return self.send(409, {"error": "Aguarde a operação atual."})
        destination = None
        try:
            if state.busy:
                raise ValueError(
                    "Aguarde ou pare a exportação antes de enviar arquivos."
                )
            params = up.parse_qs(up.urlsplit(self.path).query)
            kind = params.get("kind", [""])[0]
            if kind not in {"file", "library"}:
                raise ValueError("Tipo de envio inválido.")
            idx = int(params.get("idx", ["-1"])[0])
            if kind == "file" and not 0 <= idx < len(state.rows):
                raise ValueError("Faixa inválida.")
            name = params.get("name", [""])[0]
            suffix = Path(name).suffix.lower()
            if suffix not in core.EXTENSIONS:
                raise ValueError("Escolha um arquivo de áudio compatível.")
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_UPLOAD or state.uploaded + length > SESSION_QUOTA:
                raise ValueError("Limite: 50 MB por arquivo e 256 MB por sessão.")
            destination = state.uploads / secrets.token_hex(12)
            destination.mkdir()
            file = destination / (
                core.safe(Path(name.replace("\\", "/")).stem) + suffix
            )
            remaining = length
            with file.open("xb") as output:
                while remaining:
                    chunk = self.rfile.read(min(256 * 1024, remaining))
                    if not chunk:
                        raise ValueError("Envio incompleto. Tente novamente.")
                    output.write(chunk)
                    remaining -= len(chunk)
            core.inspect_audio(file)
            state.uploaded += length
            if kind == "library":
                state.library = state.uploads
            else:
                state.manual[idx] = file
                state.outputs.pop(idx, None)
                state.videos.pop(idx, None)
                state.rows[idx] = {"state": "wait", "info": ""}
            status, response = 200, state.status()
        except (ValueError, OSError, RuntimeError) as exc:
            if destination:
                shutil.rmtree(destination, ignore_errors=True)
            message = (
                str(exc)
                if isinstance(exc, ValueError)
                else "Não foi possível ler o áudio enviado."
            )
            status, response = 400, {"error": message}
        finally:
            state.control.release()
        self.send(status, response)

    def download(self):
        state = self.web_state
        if not state.control.acquire(False):
            return self.send(409, {"error": "Aguarde a operação atual."})
        try:
            if state.busy or not state.result.get("folder"):
                return self.send(404, {"error": "Ainda não há um set pronto."})
            folder = Path(state.result["folder"])
            with tempfile.TemporaryFile() as archive:
                with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as z:
                    for file in sorted(folder.iterdir()):
                        if file.is_file() and not file.is_symlink():
                            z.write(file, file.name)
                archive.seek(0, 2)
                size = archive.tell()
                archive.seek(0)
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header(
                    "Content-Disposition",
                    "attachment; filename*=UTF-8''" + up.quote(folder.name + ".zip"),
                )
                self.send_header("Content-Length", str(size))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                shutil.copyfileobj(archive, self.wfile)
        finally:
            state.control.release()


def main():
    port = int(os.environ.get("PORT", "3000"))
    origin = os.environ.get("SETPORT_ORIGIN", f"http://localhost:{port}")
    root = Path(os.environ.get("SETPORT_DATA", "/tmp/setport-web"))
    with WebServer(("0.0.0.0", port), origin, root) as server:

        def collect():
            while True:
                time.sleep(60)
                server.session("", create=False)

        Thread(target=collect, daemon=True).start()
        print(f"SetPort web listening on port {port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
