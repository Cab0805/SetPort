"""Playlist import and audio processing for SetPort. No Spotify audio access."""

import base64
import csv
import hashlib
import io
import json
import os
import re
import secrets
import tempfile
import time
import unicodedata
import urllib.error as ue
import urllib.parse as up
import urllib.request as ur
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from typing import Any

import mutagen
import soundfile as sf

import youtube_source as yt

PORT = 8765
HOME = f"http://127.0.0.1:{PORT}"
REDIRECT = HOME + "/callback"
AGENT = "SetPort/1.0 audio catalog"
LIMIT = 10000
MAX_AUDIO = 512 * 1024 * 1024
EXTENSIONS = {
    ".wav",
    ".wave",
    ".flac",
    ".aif",
    ".aiff",
    ".mp3",
    ".ogg",
    ".oga",
    ".m4a",
    ".opus",
}
Record = dict[str, Any]


def norm(value):
    v = unicodedata.normalize("NFKD", str(value).casefold())
    return " ".join(
        "".join(
            c if c.isalnum() else " " for c in v if not unicodedata.combining(c)
        ).split()
    )


def safe(value):
    v = re.sub(r'[<>:"/\\|?*\x00-\x1f\u202a-\u202e\u2066-\u2069]+', " ", str(value))
    v = " ".join(v.split()).strip(". ")[:115].rstrip(". ") or "Set"
    return (
        "_" + v if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", v) else v
    )


def playlist_id(url):
    m = re.fullmatch(
        r"(?:https://open\.spotify\.com/(?:intl-[a-zA-Z-]+/)?playlist/|spotify:playlist:)([0-9a-zA-Z]{22})/?(?:[?#].*)?",
        url.strip(),
    )
    if not m:
        raise ValueError(
            "Cole um link de playlist do Spotify, como https://open.spotify.com/playlist/…"
        )
    return m[1]


class NoRedirect(ur.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api_json(url, *, token="", form=None):
    headers = {"User-Agent": AGENT, "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    payload = up.urlencode(form).encode() if form else None
    req = ur.Request(url, data=payload, headers=headers)
    service = "Spotify"
    try:
        with ur.build_opener(NoRedirect).open(req, timeout=18) as r:
            data = r.read(8 * 1024 * 1024 + 1)
            if len(data) > 8 * 1024 * 1024:
                raise ValueError("Resposta muito grande.")
            return json.loads(data)
    except ue.HTTPError as exc:
        if exc.code == 429:
            raise ValueError(
                f"{service} atingiu o limite de consultas. Aguarde e tente de novo."
            ) from None
        if service == "Spotify":
            raise ValueError(
                {
                    400: "Verifique seu Client ID e o endereço de retorno no Spotify.",
                    401: "Sessão expirada. Reconecte o Spotify.",
                    403: "Acesso negado. Confira a conta e as permissões do app no Spotify.",
                    404: "Playlist inacessível. As listas editoriais do Spotify podem exigir importação por CSV.",
                }.get(exc.code, "Spotify indisponível. Tente mais tarde.")
            ) from None
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"Sem resposta válida do {service}. Confira a conexão."
        ) from exc


def challenge(verifier):
    return (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )


class Auth:
    def __init__(self):
        self.clear()

    def clear(self):
        self.state = self.verifier = self.client = self.access = ""
        self.until = self.deadline = 0.0

    def start(self, client):
        if not re.fullmatch("[A-Za-z0-9]{32}", client):
            raise ValueError("Confira o Client ID de 32 caracteres.")
        self.clear()
        self.client = client
        self.state = secrets.token_urlsafe(32)
        self.verifier = secrets.token_urlsafe(64)
        self.deadline = time.monotonic() + 600
        return "https://accounts.spotify.com/authorize?" + up.urlencode(
            {
                "client_id": client,
                "response_type": "code",
                "redirect_uri": REDIRECT,
                "state": self.state,
                "code_challenge": challenge(self.verifier),
                "code_challenge_method": "S256",
                "scope": "playlist-read-private",
            }
        )

    def finish(self, state, code, post=api_json):
        if (
            not self.state
            or not secrets.compare_digest(self.state, state)
            or time.monotonic() > self.deadline
        ):
            raise ValueError(
                "Login inválido ou expirado. Volte ao SetPort e conecte de novo."
            )
        self.state = ""
        if not code:
            raise ValueError("Login cancelado. Você pode importar um CSV.")
        response = post(
            "https://accounts.spotify.com/api/token",
            form={
                "client_id": self.client,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT,
                "code_verifier": self.verifier,
            },
        )
        self.access = response["access_token"]
        self.until = time.monotonic() + max(0, int(response["expires_in"]) - 30)
        self.verifier = ""

    def token(self):
        if not self.connected:
            raise ValueError("Conecte o Spotify para importar o link ou abra um CSV.")
        return self.access

    @property
    def connected(self):
        return bool(self.access) and time.monotonic() < self.until


def public_playlist(url, fetch=None):
    """Read only the public track metadata shown in Spotify's embedded player."""
    key = playlist_id(url)
    endpoint = "https://open.spotify.com/embed/playlist/" + key
    try:
        if fetch is None:
            req = ur.Request(endpoint, headers={"User-Agent": AGENT})
            with ur.build_opener(NoRedirect).open(req, timeout=12) as response:
                html = response.read(4_000_000).decode()
        else:
            html = fetch(endpoint)
        match = re.search(
            r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL
        )
        if not match:
            raise ValueError
        entity = json.loads(match[1])["props"]["pageProps"]["state"]["data"]["entity"]
        if entity["id"] != key or entity["type"] != "playlist":
            raise ValueError
        tracks = []
        for item in entity["trackList"]:
            uri = item.get("uri", "")
            track = re.fullmatch(r"spotify:track:([A-Za-z0-9]{22})", uri)
            artists = [
                a.strip()
                for a in (item.get("subtitle") or "").split(",\u00a0")
                if a.strip()
            ]
            tracks.append(
                {
                    "title": item.get("title") or "Item indisponível",
                    "artists": artists,
                    "ms": int(item.get("duration") or 0),
                    "url": "https://open.spotify.com/track/" + track[1]
                    if track
                    else "",
                    "skip": not (track and artists and item.get("title")),
                    "cover": "",
                    "bpm": None,
                }
            )
        name = entity["name"]
        if not isinstance(name, str) or not 0 < len(tracks) <= LIMIT:
            raise ValueError
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ValueError(
            "Não foi possível ler a playlist pública. Confira o link, conecte o Spotify ou abra um CSV."
        ) from exc
    return {
        "name": name,
        "url": "https://open.spotify.com/playlist/" + key,
        "tracks": tracks,
        "own": False,
        "public": True,
    }


def spotify(url, token, get=api_json):
    key = playlist_id(url)
    root = "https://api.spotify.com/v1/"
    me = get(root + "me", token=token)
    route = root + "playlists/" + key
    info = get(route + "?fields=name,external_urls,owner(id)", token=token)
    tracks: list[Record] = []
    while len(tracks) < LIMIT:
        page = get(route + "/items?limit=50&offset=" + str(len(tracks)), token=token)
        items = page["items"]
        for item in items:
            row = item or {}
            obj = (row.get("item") if "item" in row else row.get("track")) or {}
            artists = [a["name"] for a in (obj.get("artists") or []) if a.get("name")]
            skip = (
                obj.get("type", "track") != "track"
                or not artists
                or not obj.get("name")
            )
            tracks.append(
                {
                    "title": obj.get("name") or "Item indisponível",
                    "artists": artists,
                    "ms": int(obj.get("duration_ms") or 0),
                    "url": (obj.get("external_urls") or {}).get("spotify", ""),
                    "bpm": None,
                    "skip": skip,
                    "cover": next(
                        (
                            item["url"]
                            for item in reversed(
                                (obj.get("album") or {}).get("images") or []
                            )
                            if item.get("url", "").startswith(
                                "https://i.scdn.co/image/"
                            )
                        ),
                        "",
                    ),
                }
            )
        if not page.get("next"):
            if len(tracks) < int(page.get("total", 0)):
                raise ValueError("A lista mudou durante a leitura. Tente novamente.")
            break
        if not items or len(tracks) >= LIMIT:
            raise ValueError("A lista ficou incompleta. Importe por CSV.")
    if not tracks:
        raise ValueError("Esta playlist não tem faixas.")
    return {
        "name": info["name"],
        "url": info.get("external_urls", {}).get("spotify", ""),
        "tracks": tracks,
        "own": bool(me.get("id")) and me["id"] == info.get("owner", {}).get("id"),
    }


def csv_list(body, name="Minha playlist"):
    body = body.strip().lstrip("\ufeff")
    if not body or len(body) > 8 * 1024 * 1024:
        raise ValueError("Escolha um CSV preenchido de até 8 MB.")
    first = body.splitlines()[0]
    sep = max([",", ";", "\t"], key=first.count)
    rows = csv.DictReader(io.StringIO(body), delimiter=sep)
    result: list[Record] = []
    for row in rows:
        fields = {norm(k): (v or "").strip() for k, v in row.items() if k}

        def pick(*keys, fields=fields):
            return next((fields[k] for k in keys if fields.get(k)), "")

        title = pick(
            "track name",
            "track",
            "name",
            "title",
            "titulo",
            "faixa",
            "musica",
            "track title",
        )
        artist = pick(
            "artist name s",
            "artist names",
            "artist name",
            "artists",
            "artist",
            "artista",
            "artistas",
        )
        if not title or not artist:
            raise ValueError("O CSV precisa das colunas Título e Artista preenchidas.")
        if len(result) >= LIMIT:
            raise ValueError("Importe até 10.000 faixas por vez.")
        ms = pick("duration ms", "duracao ms", "durationms")
        bpm = pick("bpm", "tempo").replace(",", ".")
        link = pick("url", "spotify", "track url")
        result.append(
            {
                "title": title[:400],
                "artists": [x.strip() for x in artist.split(";") if x.strip()],
                "ms": int(ms) if ms.isdigit() and len(ms) <= 9 else 0,
                "bpm": float(bpm) if re.fullmatch(r"\d{1,3}(\.\d+)?", bpm) else None,
                "url": link
                if re.match(r"^https://open\.spotify\.com/track/", link)
                else "",
            }
        )
    if not result or not all(a["artists"] for a in result):
        raise ValueError("Nenhuma faixa válida no CSV.")
    return {"name": name[:150], "url": "", "tracks": result, "own": True}


def match(track, title, artist, duration):
    if not track["artists"] or not norm(track["title"]) or not norm(artist):
        return False
    if track["ms"] and (not duration or abs(track["ms"] - duration) > 3000):
        return False
    primary = norm(track["artists"][0])
    full = norm(" ".join(track["artists"]))
    if norm(artist) not in (primary, full):
        return False
    return norm(title) in (
        norm(track["title"]),
        norm(primary + " " + track["title"]),
        norm(full + " " + track["title"]),
    )


@dataclass
class Audio:
    path: Path
    ext: str
    subtype: str
    rate: int
    channels: int
    frames: int
    bitrate: int = 0
    precision: int = 0

    @property
    def lossless(self):
        return self.subtype.startswith("PCM_") or self.subtype in {
            "FLOAT",
            "DOUBLE",
            "ALAC",
        }

    @property
    def rank(self):
        bits = {
            "PCM_S8": 8,
            "PCM_U8": 8,
            "PCM_16": 16,
            "PCM_24": 24,
            "PCM_32": 32,
            "FLOAT": 32,
            "DOUBLE": 64,
            "ALAC": self.precision,
        }
        return (
            self.lossless,
            self.channels >= 2,
            bits.get(self.subtype, 0),
            self.rate,
            self.bitrate,
        )

    @property
    def ms(self):
        return round(1000 * self.frames / self.rate)

    @property
    def details(self):
        kind = self.ext[1:].upper()
        extra = (
            (f"{self.rank[2]} bits" if self.rank[2] else "sem perdas")
            if self.lossless
            else f"{round(self.bitrate / 1000)} kbps"
        )
        return f"{kind} · {extra} · {self.rate / 1000:g} kHz"


def inspect_audio(path):
    if path.suffix.lower() == ".m4a":
        audio = mutagen.File(path)
        if not audio or not hasattr(audio.info, "codec") or not audio.info.length:
            raise ValueError("Arquivo M4A inválido.")
        info = audio.info
        return Audio(
            path,
            ".m4a",
            "ALAC" if "alac" in info.codec.lower() else "AAC",
            info.sample_rate,
            info.channels,
            round(info.length * info.sample_rate),
            info.bitrate,
            getattr(info, "bits_per_sample", 0) or 0,
        )
    with sf.SoundFile(str(path)) as f:
        ext = {
            "WAV": ".wav",
            "WAVEX": ".wav",
            "FLAC": ".flac",
            "AIFF": ".aiff",
            "MP3": ".mp3",
            "OGG": ".ogg",
        }.get(f.format)
        if (
            not ext
            or f.frames <= 0
            or f.channels not in (1, 2)
            or f.samplerate < 8000
            or f.samplerate > 384000
        ):
            raise ValueError("Formato, canais ou frequência incompatíveis.")
        return Audio(
            path,
            ext,
            f.subtype,
            f.samplerate,
            f.channels,
            f.frames,
            round(path.stat().st_size * 8 / f.frames * f.samplerate),
        )


def labels(path):
    try:
        meta = mutagen.File(path, easy=True)
        if meta and meta.tags:
            title = meta.get("title") or meta.get("TIT2")
            artist = meta.get("artist") or meta.get("TPE1")
            if title and artist:
                return str(title[0]), str(artist[0])
    except (ValueError, OSError, mutagen.MutagenError, TypeError, IndexError, KeyError):
        pass
    stem = re.sub(r"^\d{1,4}\s*(?:[-._]\s*|\s+)", "", path.stem)
    pieces = re.split(r"\s+[-–—]\s+", stem, maxsplit=1)
    if len(pieces) == 2:
        return pieces[1], pieces[0]
    return stem, ""


def build_index(library, stop):
    index: dict[tuple[str, str], list[Audio]] = {}
    for folder, dirs, files in os.walk(library, followlinks=False):
        dirs[:] = [name for name in dirs if not name.startswith("SetPort - ")]
        for name in files:
            if stop.is_set():
                return index
            path = Path(folder, name)
            if path.suffix.lower() not in EXTENSIONS or path.is_symlink():
                continue
            try:
                title, artist = labels(path)
                if not artist:
                    continue
                audio = inspect_audio(path)
                if artist:
                    index.setdefault((norm(title), norm(artist)), []).append(audio)
            except (OSError, ValueError, RuntimeError, mutagen.MutagenError):
                continue
    return index


def best_local(index, t):
    choices = []
    for artist in (t["artists"][0], " ".join(t["artists"])):
        for audio in index.get((norm(t["title"]), norm(artist)), []):
            if match(t, t["title"], artist, audio.ms):
                choices.append(audio)
    return max(choices, key=lambda x: x.rank, default=None)


def emit(src, folder, stem, mode, temp, stop):
    convert = mode == "wav" and src.lossless and src.ext not in (".wav", ".m4a")
    ext = ".wav" if convert else src.ext
    stage = temp / ("output" + ext)
    dest = folder / (stem + ext)
    if convert:
        subtype = "PCM_U8" if src.subtype == "PCM_S8" else src.subtype
        dtype = {"DOUBLE": "float64", "FLOAT": "float32"}.get(src.subtype, "int32")
        with (
            sf.SoundFile(str(src.path)) as audio,
            sf.SoundFile(
                str(stage),
                mode="w",
                format="WAV",
                subtype=subtype,
                samplerate=src.rate,
                channels=src.channels,
            ) as out,
        ):
            while data := audio.buffer_read(65536, dtype=dtype):
                if stop.is_set():
                    raise InterruptedError()
                out.buffer_write(data, dtype=dtype)
    else:
        with src.path.open("rb") as reader, stage.open("xb") as writer:
            while chunk := reader.read(256 * 1024):
                if stop.is_set():
                    raise InterruptedError()
                writer.write(chunk)
    checked = inspect_audio(stage)
    if (src.frames, src.channels, src.rate) != (
        checked.frames,
        checked.channels,
        checked.rate,
    ):
        raise ValueError("Falha ao verificar a duração do áudio.")
    if dest.exists():
        raise ValueError("Já existe um arquivo com esse nome.")
    stage.rename(dest)
    return dest.name, checked.details


def spreadsheet(value):
    s = str(value or "").replace("\r", " ").replace("\n", " ")
    return "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s


def report(folder, pl, rows):
    with (
        (folder / "Faixas.csv").open("w", encoding="utf-8-sig", newline="") as f,
        (folder / "Set.m3u8").open("w", encoding="utf-8", newline="\n") as m,
    ):
        m.write("#EXTM3U\n")
        writer = csv.writer(f, delimiter=";")
        writer.writerow(
            [
                "Nº",
                "Título",
                "Artista",
                "BPM",
                "Duração (ms)",
                "Status",
                "Arquivo",
                "Detalhes",
                "Spotify",
                "Canal",
                "Vídeo",
                "Fonte",
            ]
        )
        for i, (track, row) in enumerate(zip(pl["tracks"], rows), 1):
            artist = ", ".join(track["artists"])
            title = track["title"]
            state = {
                "ok": "Salva",
                "missing": "Pendente",
                "error": "Erro",
                "wait": "Não processada",
                "skip": "Ignorada",
            }[row["state"]]
            writer.writerow(
                map(
                    spreadsheet,
                    [
                        i,
                        title,
                        artist,
                        track.get("bpm"),
                        track["ms"],
                        state,
                        row.get("file"),
                        row.get("info"),
                        track.get("url"),
                        row.get("channel"),
                        row.get("videoTitle"),
                        row.get("source"),
                    ],
                )
            )
            if row.get("file"):
                m.write(
                    f"#EXTINF:{row['seconds']},{safe(artist + ' - ' + title)}\n{row['file']}\n"
                )


def new_folder(parent, name):
    parent.mkdir(parents=True, exist_ok=True)
    for i in range(1000):
        path = parent / (
            "SetPort - " + safe(name)[:45].rstrip(". ") + (f" ({i + 1})" if i else "")
        )
        try:
            path.mkdir()
            return path
        except FileExistsError:
            pass
    raise ValueError("Escolha outra pasta de saída.")


def process_one(
    i,
    track,
    local,
    manual,
    folder,
    temp,
    mode,
    lossless,
    online,
    stop,
    video,
    fallback,
    progress,
):
    def update(message):
        progress({"done": i, "message": message + " · " + track["title"]})

    stem = f"{i + 1:02d} - " + safe(
        ", ".join(track["artists"]) + " - " + track["title"]
    )
    src = inspect_audio(manual) if manual else best_local(local, track)
    if src and lossless and not src.lossless:
        src = None
    if online and not manual and (not src or video):
        return yt.save(track, folder, stem, temp, mode, stop, update, video, fallback)
    if not src:
        return {"state": "missing", "info": "Sem cópia compatível na biblioteca"}
    origin = "Manual" if manual else "Biblioteca"
    original = src
    if mode != "mp3":
        try:
            if mode == "wav" and (not src.lossless or src.ext == ".m4a"):
                update("Convertendo para WAV")
                src = inspect_audio(yt.to_wav(src.path, temp / "converted.wav", stop))
            filename, quality = emit(src, folder, stem, mode, temp, stop)
        except (ValueError, RuntimeError):
            if mode != "wav" or not fallback:
                raise
            mode = "mp3"
            origin += " · alternativa ao WAV"
    if mode == "mp3":
        src = original
        if src.ext != ".mp3":
            update("Convertendo para MP3")
            src = inspect_audio(yt.to_mp3(src.path, temp / "converted.mp3", stop))
            if abs(src.ms - original.ms) > 200:
                raise ValueError("Falha ao verificar a duração do MP3.")
        filename, quality = emit(src, folder, stem, mode, temp, stop)
    return {
        "state": "ok",
        "file": filename,
        "info": f"{origin} · {quality}",
        "source": "",
        "seconds": round(src.ms / 1000),
    }


def prepare(
    pl,
    destination,
    *,
    progress: Callable[[Record], None] = lambda ev: None,
    library=None,
    manual=None,
    mode="wav",
    lossless=False,
    online=False,
    videos=None,
    fallback=True,
    stop=None,
):
    stop = stop or Event()
    manual = manual or {}
    videos = videos or {}
    if mode not in {"wav", "original", "mp3"}:
        raise ValueError("Formato inválido.")
    online = bool(online and pl.get("own"))
    progress(
        {"message": "Lendo biblioteca…" if library else "Preparando pasta…", "done": 0}
    )
    index = build_index(library, stop) if library else {}
    folder = new_folder(destination, pl["name"])
    rows: list[Record] = [{"state": "wait", "info": ""} for t in pl["tracks"]]
    for i, track in enumerate(pl["tracks"]):
        if stop.is_set():
            break
        progress({"message": track["title"], "done": i})
        try:
            if track.get("skip"):
                rows[i] = {
                    "state": "skip",
                    "info": "Item do Spotify indisponível ou sem música",
                }
            else:
                with tempfile.TemporaryDirectory(dir=folder) as tmp:
                    rows[i] = process_one(
                        i,
                        track,
                        index,
                        manual.get(i),
                        folder,
                        Path(tmp),
                        mode,
                        lossless,
                        online,
                        stop,
                        videos.get(i),
                        fallback,
                        progress,
                    )
        except InterruptedError:
            break
        except Exception as exc:  # noqa: BLE001 - isolate a failed decoder or download to this track
            msg = (
                str(exc)
                if isinstance(exc, ValueError) and len(str(exc)) <= 90
                else "Falha de leitura ou download. Confira o arquivo e a conexão."
            )
            rows[i] = {"state": "error", "info": msg}
        progress({"message": track["title"], "done": i + 1, "row": rows[i], "idx": i})
    report(folder, pl, rows)
    return {
        "folder": str(folder),
        "rows": rows,
        "ok": sum(row["state"] == "ok" for row in rows),
        "stopped": stop.is_set(),
    }
