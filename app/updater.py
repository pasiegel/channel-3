"""Checks for and installs updates to the bundled yt-dlp.exe.

yt-dlp needs periodic updates as YouTube changes its site -- this isn't
about the app itself, just the bundled binary that mpv's ytdl_hook shells
out to. Since it's invoked fresh by mpv on every use (not loaded once at
startup), replacing the file takes effect immediately -- no app restart
needed after an update.
"""
import os
import subprocess
import sys
import tempfile

import requests

from app.paths import LIB_DIR

RELEASES_API = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"

# yt-dlp ships a different standalone-binary release asset per platform --
# Windows and Linux get generic names, Mac gets its own (there's also
# yt-dlp_macos_legacy for older macOS versions, not used here).
if sys.platform == "win32":
    YTDLP_FILENAME = "yt-dlp.exe"
    YTDLP_ASSET_NAME = "yt-dlp.exe"
elif sys.platform == "darwin":
    YTDLP_FILENAME = "yt-dlp_macos"
    YTDLP_ASSET_NAME = "yt-dlp_macos"
else:
    YTDLP_FILENAME = "yt-dlp"
    YTDLP_ASSET_NAME = "yt-dlp"

YTDLP_PATH = os.path.join(LIB_DIR, YTDLP_FILENAME)

# avoid flashing a console window on Windows when shelling out; this kwarg
# is Windows-only, so it's built into subprocess_kwargs() instead of passed
# unconditionally (creationflags raises ValueError on other platforms).
CREATE_NO_WINDOW = 0x08000000


def _subprocess_kwargs():
    if sys.platform == "win32":
        return {"creationflags": CREATE_NO_WINDOW}
    return {}


def get_current_version():
    """Returns the bundled yt-dlp's version string, or None if it can't be
    determined (missing file, or --version failed)."""
    if not os.path.isfile(YTDLP_PATH):
        return None
    try:
        result = subprocess.run(
            [YTDLP_PATH, "--version"],
            capture_output=True, text=True, timeout=10,
            **_subprocess_kwargs(),
        )
        return result.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _version_tuple(version):
    """yt-dlp versions are date-based (YYYY.MM.DD[.PATCH]) -- compare
    numerically where possible so e.g. 2026.7.4 < 2026.10.1 correctly."""
    parts = []
    for piece in version.split("."):
        try:
            parts.append(int(piece))
        except ValueError:
            parts.append(piece)
    return tuple(parts)


def is_newer(latest, current):
    if not current:
        return True
    try:
        return _version_tuple(latest) > _version_tuple(current)
    except TypeError:
        return latest != current


def get_latest_release():
    """Returns (version, download_url) for the latest yt-dlp release asset
    matching this platform (see YTDLP_ASSET_NAME above)."""
    resp = requests.get(RELEASES_API, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    version = data["tag_name"].lstrip("v")
    download_url = None
    for asset in data.get("assets", []):
        if asset.get("name") == YTDLP_ASSET_NAME:
            download_url = asset.get("browser_download_url")
            break
    if not download_url:
        raise RuntimeError(f"{YTDLP_ASSET_NAME} asset not found in latest release")
    return version, download_url


def download_and_install(download_url):
    """Downloads the new yt-dlp binary to a temp file, then atomically swaps
    it in over the old one. Raises on failure (network error, or the
    destination folder isn't writable -- e.g. installed under
    Program Files without elevation)."""
    os.makedirs(LIB_DIR, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=LIB_DIR)
    try:
        with os.fdopen(fd, "wb") as f:
            with requests.get(download_url, stream=True, timeout=30) as resp:
                resp.raise_for_status()
                for chunk in resp.iter_content(chunk_size=1024 * 256):
                    f.write(chunk)
        if sys.platform != "win32":
            os.chmod(tmp_path, 0o755)  # downloaded file has no execute bit yet
        os.replace(tmp_path, YTDLP_PATH)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
