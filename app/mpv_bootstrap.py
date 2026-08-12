"""Must be imported before `import mpv` anywhere in the app.

Ensures the bundled libmpv DLL and standalone yt-dlp.exe (both in lib/) are
discoverable on Windows before python-mpv tries to ctypes.CDLL() the DLL,
and before mpv's internal ytdl_hook shells out looking for "yt-dlp" on PATH.
"""
import os

from app.paths import LIB_DIR

if os.path.isdir(LIB_DIR):
    os.environ["PATH"] = LIB_DIR + os.pathsep + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"):
        try:
            os.add_dll_directory(LIB_DIR)
        except OSError:
            pass
