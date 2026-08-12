"""Loads the bundled VCR OSD Mono font privately for this process only, via
Windows' AddFontResourceEx(..., FR_PRIVATE). This makes the authentic font
available to Tkinter without requiring a system-wide font install -- so the
packaged exe looks right out of the box on any Windows PC, not just ones
where someone manually installed the font.

Must run before the Tk root is created (theme.py resolves the font family
by asking Tk for its font list, which only sees fonts registered by the
time that query runs).

Windows-only: there's no stdlib equivalent for a private, process-scoped
font install on Linux (fontconfig) or Mac (CoreText) -- doing that
properly needs real platform-specific font-registration APIs, not just a
different ctypes call. On those platforms this is a no-op; theme.py's font
fallback chain picks a reasonable substitute monospace font instead (or
VCR OSD Mono itself, if the user happens to have it installed system-wide).
"""
import os
import sys

from app.paths import LIB_DIR

FR_PRIVATE = 0x10


def load_bundled_fonts():
    if sys.platform != "win32":
        return
    import ctypes
    ttf_path = os.path.join(LIB_DIR, "VCR_OSD_MONO.ttf")
    if os.path.isfile(ttf_path):
        ctypes.windll.gdi32.AddFontResourceExW(ttf_path, FR_PRIVATE, 0)
