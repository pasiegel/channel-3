import os
import sys


def get_base_dir():
    """Directory user-facing files (config.json) live next to.

    In dev this is the project root. When frozen by PyInstaller, this is the
    folder containing the .exe itself (not the internal resources folder),
    so config.json stays visible/editable next to the app.
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_lib_dir():
    """Directory bundled binaries (libmpv-2.dll, yt-dlp.exe) live in.

    In dev this is <project root>/lib. When frozen with PyInstaller's
    --onedir mode, bundled data/binaries land under sys._MEIPASS (which in
    onedir mode is the persistent "_internal" folder, not a temp
    extraction), so we anchor there instead of next to the .exe.
    """
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, "lib")
    return os.path.join(BASE_DIR, "lib")


BASE_DIR = get_base_dir()
LIB_DIR = get_lib_dir()
