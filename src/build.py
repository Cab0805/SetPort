"""Run in this folder using a clean venv with requirements-dev.txt installed."""

import shutil
import sys
from pathlib import Path

import imageio_ffmpeg
import PyInstaller.__main__


def build():
    folder = Path("build") / "media"
    folder.mkdir(parents=True, exist_ok=True)
    node = shutil.which("node")
    if not node:
        raise SystemExit(
            "Instale Node.js 22.23.5 ou posterior para montar a versão portátil."
        )
    shutil.copyfile(imageio_ffmpeg.get_ffmpeg_exe(), folder / "ffmpeg.exe")
    shutil.copyfile(node, folder / "node.exe")
    options = [
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name",
        "SetPort",
        "--log-level",
        "WARN",
        "--icon",
        "SetPort.ico",
        "--add-binary",
        str((folder / "ffmpeg.exe").resolve()) + ":tools",
        "--add-binary",
        str((folder / "node.exe").resolve()) + ":tools",
        "--collect-all",
        "yt_dlp_ejs",
        "--collect-submodules",
        "yt_dlp.extractor.youtube",
        "--copy-metadata",
        "yt-dlp",
        "--copy-metadata",
        "yt-dlp-ejs",
        "--exclude-module",
        "imageio_ffmpeg",
        "--collect-all",
        "_soundfile_data",
        "--hidden-import",
        "_cffi_backend",
        "--exclude-module",
        "pytest",
        "--exclude-module",
        "playwright",
        "--exclude-module",
        "coverage",
        "--exclude-module",
        "mypy",
        "--exclude-module",
        "ruff",
    ]
    for file in (
        "index.html",
        "ui.js",
        "player.js",
        "sleeve.svg",
        "dmsans.woff2",
        "style.css",
        "icon.svg",
        "spotify.svg",
        "licenses",
    ):
        options.extend(
            ["--add-data", file + (":licenses" if file == "licenses" else ":.")]
        )
    if len(sys.argv) > 1:
        options.extend(["--add-data", str(Path(sys.argv[1]).resolve()) + ":."])
    PyInstaller.__main__.run([*options, "app.py"])


if __name__ == "__main__":
    build()
