"""Search for recordings, obtain public media and validate both output formats."""

import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.parse as up
from pathlib import Path
from typing import Any

import mutagen.mp3
import soundfile as sf
from yt_dlp import YoutubeDL
from yt_dlp.postprocessor.ffmpeg import FFmpegPostProcessor
from yt_dlp.utils import DownloadError, download_range_func

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 700 * 1024 * 1024
VIDEO = r"[a-zA-Z0-9_-]{11}"
WATCH = "https://www.youtube.com/watch?v="


class Unavailable(ValueError):
    """A restricted or unavailable item must not be retried in another format."""


def video_id(url):
    p = up.urlsplit(url.strip())
    key = ""
    if (
        p.scheme == "https"
        and p.netloc
        in {"www.youtube.com", "youtube.com", "music.youtube.com", "m.youtube.com"}
        and p.path == "/watch"
    ):
        key = up.parse_qs(p.query).get("v", [""])[0]
    if p.scheme == "https" and p.netloc == "youtu.be":
        key = p.path[1:]
    if not re.fullmatch(VIDEO, key):
        raise ValueError("Use um link de vídeo do YouTube ou youtu.be.")
    return key


def words(txt):
    s = unicodedata.normalize("NFKD", str(txt or "").casefold())
    return re.findall(
        r"[^\W_]+", "".join(c for c in s if not unicodedata.combining(c)), re.UNICODE
    )


def query(track):
    return track["artists"][0] + " " + track["title"] + " audio"


def score(t, v):
    if not re.fullmatch(VIDEO, str(v.get("id") or "")):
        return 0
    if v.get("availability") not in (None, "public", "unlisted") or v.get(
        "live_status"
    ) in {"is_live", "is_upcoming", "post_live"}:
        return 0
    sec = v.get("duration") or 0
    delta = abs(t["ms"] / 1000 - sec) if t["ms"] else 0
    if not 0 < sec <= 3600 or delta > 5:
        return 0
    name = words(v.get("title"))
    channel = words(v.get("channel") or v.get("uploader"))
    song = words(t["title"])
    artist = words(t["artists"][0])
    if not artist or not song or not name:
        return 0

    def has(tokens, target):
        return " " + " ".join(tokens) + " " in " " + " ".join(target) + " "

    if not has(artist, channel) and not has(artist, name):
        return 0
    versions = {
        "live",
        "ao",
        "vivo",
        "cover",
        "karaoke",
        "remix",
        "edit",
        "dub",
        "rework",
        "flip",
        "bootleg",
        "instrumental",
        "sped",
        "slowed",
        "mashup",
        "extended",
        "acoustic",
        "acustico",
        "8d",
        "nightcore",
        "loop",
        "pitched",
        "bassboosted",
        "mixed",
        "reprise",
        "alternate",
    }
    if (set(name) & versions) - (set(song) & versions) - set(artist):
        return 0
    if (set(song) & versions) - set(name):
        return 0
    required = set(song) - {"ft", "feat", "featuring"}
    if not required.issubset(set(name)):
        return 0
    if (
        len(song) == 1
        and name.count(song[0]) <= artist.count(song[0])
        and not has(artist, channel)
    ):
        return 0
    if "feat" in name or "ft" in name:
        marker = "feat" if "feat" in name else "ft"
        following = name[name.index(marker) + 1 :]
        if (
            following
            and following[0] not in set(words(" ".join(t["artists"]))) | required
        ):
            return 0
    value = 70 - delta * 3
    if has(artist, channel):
        value += 22
    if "topic" in channel or v.get("channel_is_verified"):
        value += 8
    if "official" in name or "records" in channel:
        value += 6
    if name == song:
        value += 9
    if "lyrics" in name:
        value -= 8
    return value


def select(track, items):
    pairs = [(score(track, v), v) for v in items if isinstance(v, dict)]
    points, best = max(pairs, key=lambda pair: pair[0], default=(0, None))
    return best if points > 0 else None


def ffmpeg():
    bundled = ROOT / "tools" / "ffmpeg.exe"
    if bundled.is_file():
        return str(bundled)
    if getattr(sys, "frozen", False):
        raise ValueError("FFmpeg ausente do pacote.")
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


class Quiet:
    def debug(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        pass


def settings():
    node = ROOT / "tools" / "node.exe"
    runtime = str(node) if node.is_file() else shutil.which("node")
    return {
        "quiet": True,
        "no_warnings": True,
        "logger": Quiet(),
        "noplaylist": True,
        "cachedir": False,
        "js_runtimes": {"node": {"path": runtime}} if runtime else {},
        "socket_timeout": 17,
        "retries": 2,
        "extractor_retries": 1,
        "fragment_retries": 2,
        "skip_unavailable_fragments": False,
        "max_filesize": MAX_BYTES,
        "overwrites": False,
        "windowsfilenames": True,
        "updatetime": False,
        "ffmpeg_location": ffmpeg(),
        "fixup": "never",
    }


def search(track):
    try:
        with YoutubeDL(
            {**settings(), "extract_flat": True, "skip_download": True}
        ) as y:
            entries: dict[str, dict[str, Any]] = {}
            queries = [query(track), " ".join(track["artists"]) + " " + track["title"]]
            for term in queries:
                result = y.extract_info("ytsearch12:" + term, download=False)
                for item in (result or {}).get("entries") or []:
                    if not isinstance(item, dict):
                        continue
                    key = str(item.get("id") or "")
                    if not re.fullmatch(VIDEO, key):
                        continue
                    if key not in entries or score(track, item) > score(
                        track, entries[key]
                    ):
                        entries[key] = item
                if select(track, entries.values()):
                    break
            return list(entries.values())
    except DownloadError as exc:
        raise ValueError(
            "Busca do YouTube indisponível. Confira a conexão e tente novamente."
        ) from exc


def fetch(key, temp, kind, stop, update, clip=None):
    if not re.fullmatch(VIDEO, key):
        raise ValueError("Vídeo inválido.")
    if stop.is_set():
        raise InterruptedError()

    def hook(status):
        if stop.is_set():
            raise InterruptedError()
        total = status.get("total_bytes") or status.get("total_bytes_estimate")
        done = status.get("downloaded_bytes") or 0
        if done > MAX_BYTES:
            raise ValueError("O arquivo excede o limite de 700 MB.")
        if total and status.get("status") == "downloading":
            update(f"Baixando áudio · {min(100, round(100 * done / total))}%")

    opts = settings()
    opts.update(
        outtmpl=str(temp).replace("%", "%%") + "/" + kind + ".%(ext)s",
        progress_hooks=[hook],
        format="bestaudio/best"
        if kind == "audio"
        else "bestaudio[ext=m4a]/best[acodec!=none]/bestaudio",
    )
    if clip:
        opts["download_ranges"] = download_range_func(None, [tuple(clip)])
        # Stream copy seeks to the preceding packet cluster. Decode the requested
        # interval directly to PCM so the intermediate adds no lossy encode.
        opts["force_keyframes_at_cuts"] = True
        opts["external_downloader_args"] = {
            "ffmpeg_o": ["-vn", "-c:a", "pcm_s24le", "-f", "wav"]
        }
    # yt-dlp checks partial-download support outside the downloader instance.
    location = FFmpegPostProcessor._ffmpeg_location
    token = location.set(opts["ffmpeg_location"])
    try:
        with YoutubeDL(opts) as y:
            data = y.extract_info(WATCH + key, download=True)
    except DownloadError as err:
        if stop.is_set():
            raise InterruptedError() from err
        if "requested format is not available" in str(err).lower():
            raise ValueError("Formato indisponível.") from err
        raise Unavailable(
            "YouTube indisponível ou acesso restrito. Confira o link."
        ) from err
    finally:
        location.reset(token)
    if stop.is_set():
        raise InterruptedError()
    if not data or data.get("id") != key:
        raise Unavailable("Vídeo indisponível.")
    ext = data.get("ext") or ""
    if not re.fullmatch(r"[a-zA-Z0-9]{2,6}", ext):
        raise ValueError("Formato inválido.")
    path = temp / (kind + "." + ext)
    if not path.is_file() or path.stat().st_size < 1:
        raise ValueError("Mídia incompleta ou acima do limite.")
    return path, data


def execute(args, stop):
    if stop.is_set():
        raise InterruptedError()
    cmd = [
        ffmpeg(),
        "-v",
        "error",
        "-nostdin",
        "-xerror",
        "-protocol_whitelist",
        "file,pipe",
        *map(str, args),
    ]
    with subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as proc:
        deadline = time.monotonic() + 480
        while proc.poll() is None:
            if stop.wait(0.1) or time.monotonic() > deadline:
                proc.kill()
                proc.wait()
                if stop.is_set():
                    raise InterruptedError()
                raise ValueError("A conversão excedeu o tempo disponível.")
        if proc.returncode:
            raise ValueError("O FFmpeg não conseguiu validar a mídia.")


def to_wav(media, target, stop):
    execute(
        [
            "-i",
            media,
            "-map",
            "0:a:0",
            "-vn",
            "-map_metadata",
            "-1",
            "-c:a",
            "pcm_s24le",
            "-n",
            target,
        ],
        stop,
    )
    info = sf.info(str(target))
    if info.frames < 1 or info.subtype != "PCM_24":
        raise ValueError("WAV inválido.")
    return target


def to_mp3(media, target, stop):
    execute(
        [
            "-i",
            media,
            "-map",
            "0:a:0",
            "-vn",
            "-map_metadata",
            "-1",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "320k",
            "-ar",
            "48000",
            "-id3v2_version",
            "3",
            "-n",
            target,
        ],
        stop,
    )
    try:
        info: Any = mutagen.mp3.MP3(target).info
    except mutagen.MutagenError as exc:
        raise ValueError("MP3 inválido.") from exc
    if not info or info.layer != 3 or info.bitrate != 320000 or info.length <= 0:
        raise ValueError("MP3 inválido.")
    return target


def save(track, folder, stem, temp, mode, stop, update, override=None, fallback=True):
    if stop.is_set():
        raise InterruptedError()
    if override:
        return save_candidate(
            track, folder, stem, temp, mode, stop, update, {}, override, fallback
        )
    candidates = [track["youtube"]] if track.get("youtube") else []
    if not candidates:
        update("Buscando versões no YouTube")
        candidates = sorted(
            (v for v in search(track) if isinstance(v, dict) and score(track, v) > 0),
            key=lambda v: score(track, v),
            reverse=True,
        )
    if stop.is_set():
        raise InterruptedError()
    if not candidates:
        return {
            "state": "missing",
            "info": "Nenhuma versão compatível no YouTube. Confira título, artista e duração.",
        }
    # Each candidate gets a separate staging folder: a failed partial download
    # must never become the input for the next recording.
    last_error = None
    seen: set[str] = set()
    for candidate in candidates:
        key = candidate.get("id")
        if key in seen:
            continue
        if len(seen) >= 3:
            break
        seen.add(key)
        if stop.is_set():
            raise InterruptedError()
        attempt = temp / str(len(seen))
        attempt.mkdir()
        try:
            return save_candidate(
                track,
                folder,
                stem,
                attempt,
                mode,
                stop,
                update,
                candidate,
                None,
                fallback,
            )
        except (ValueError, RuntimeError) as exc:
            last_error = exc
            update("Verificando outra versão no YouTube")
    raise ValueError(
        "Não foi possível obter as versões encontradas no YouTube. Tente novamente."
    ) from last_error


def save_candidate(
    track, folder, stem, temp, mode, stop, update, candidate, override, fallback
):
    key = override or candidate.get("id")
    if not key:
        return {"state": "missing", "info": "Sem versão compatível. Escolha um vídeo."}
    clip = candidate.get("clip") if not override else None
    source = WATCH + key + (f"&t={int(clip[0])}s" if clip else "")
    attempts = [("audio", mode)]
    if mode == "wav" and fallback:
        attempts.append(("audio", "mp3"))
    if mode == "mp3" or fallback:
        attempts.append(("alternate", "mp3"))
    media = None
    meta = {}
    for kind, output in attempts:
        if stop.is_set():
            raise InterruptedError()
        try:
            if media is None or kind == "alternate":
                if kind == "audio" and output != mode:
                    continue
                update(
                    "Obtendo áudio"
                    if kind == "audio"
                    else "Tentando outra fonte de áudio"
                )
                media, meta = fetch(
                    key, temp, kind, stop, update, **({"clip": clip} if clip else {})
                )
            update("Convertendo para " + output.upper())
            if output == "wav":
                ready = to_wav(media, temp / "convertido.wav", stop)
                info = sf.info(str(ready))
                duration = info.duration
                fmt = f"WAV · 24 bits · {info.samplerate / 1000:g} kHz"
            else:
                ready = to_mp3(media, temp / (kind + "-convertido.mp3"), stop)
                duration = sf.info(str(ready)).duration
                fmt = "MP3 · 320 kbps" + (
                    " · alternativa ao WAV" if mode == "wav" else ""
                )
            expected = (clip[1] - clip[0]) if clip else meta.get("duration")
            if not duration or (expected and abs(duration - expected) > 2.1):
                raise ValueError("Arquivo incompleto.")
            if (
                not override
                and track.get("ms")
                and abs(duration - track["ms"] / 1000) > 5.5
            ):
                raise Unavailable("Duração diferente da playlist. Escolha outro vídeo.")
            if stop.is_set():
                raise InterruptedError()
            dest = folder / (stem + ready.suffix)
            if dest.exists():
                raise FileExistsError()
            ready.rename(dest)
            return {
                "state": "ok",
                "file": dest.name,
                "source": source,
                "seconds": round(duration),
                "info": "YouTube · " + fmt,
                "videoTitle": meta.get("title", ""),
                "channel": meta.get("channel", ""),
            }
        except (InterruptedError, Unavailable):
            raise
        except (ValueError, RuntimeError):
            if (kind, output) == attempts[-1]:
                raise
    raise ValueError("Sem formato disponível.")
