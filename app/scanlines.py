import sys
import tkinter as tk

# -transparentcolor (and -disabled, used below) are Windows-only Tk window
# attributes -- there's no portable Tk equivalent for true colorkey window
# transparency on X11/Aqua, so this effect is Windows-only for now. show()
# silently no-ops on other platforms rather than raising a TclError.
SUPPORTED = sys.platform == "win32"

LINE_SPACING = 4
TRANSPARENT_KEY = "#123456"  # an arbitrary color unlikely to appear elsewhere
LINE_COLOR = "#000000"
# Stippling the lines matters here beyond just "looks lighter": since gaps
# in the stipple pattern fall through to the canvas's own background
# (TRANSPARENT_KEY), a stippled line is genuinely partly see-through at
# the OS compositing level -- not just a dimmer solid color.
LINE_STIPPLE = "gray25"


class ScanlineOverlay:
    """A CRT-scanline overlay implemented as a borderless, always-on-top
    Toplevel window using Tk's Windows-only `-transparentcolor` attribute:
    any pixel painted TRANSPARENT_KEY becomes truly see-through (and
    click-through) at the OS compositing level, while the drawn scanline
    stripes (a different color) remain visible on top of whatever's
    beneath -- a plain same-colored Canvas can't do this, since Tkinter
    has no alpha blending and would just paint over/hide the real content.

    Tracks the parent window's position/size via <Configure> so it stays
    aligned as the window moves, resizes, or toggles fullscreen.
    """

    def __init__(self, parent):
        self.parent = parent
        self.window = None
        self.canvas = None
        self._visible = False

    def _ensure_window(self):
        if self.window is not None:
            return
        self.window = tk.Toplevel(self.parent)
        self.window.overrideredirect(True)
        self.window.wm_attributes("-topmost", True)
        self.window.wm_attributes("-transparentcolor", TRANSPARENT_KEY)
        self.window.attributes("-disabled", True)  # let clicks pass through instead of focusing this window

        self.canvas = tk.Canvas(self.window, bg=TRANSPARENT_KEY, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)

        self.parent.bind("<Configure>", lambda e: self._sync_geometry(), add="+")

    def _sync_geometry(self):
        if not self._visible or self.window is None:
            return
        try:
            x, y = self.parent.winfo_rootx(), self.parent.winfo_rooty()
            width, height = self.parent.winfo_width(), self.parent.winfo_height()
        except tk.TclError:
            return
        self.window.geometry(f"{width}x{height}+{x}+{y}")
        self._redraw(width, height)

    def _redraw(self, width, height):
        self.canvas.delete("all")
        for y in range(0, height, LINE_SPACING):
            self.canvas.create_line(0, y, width, y, fill=LINE_COLOR, stipple=LINE_STIPPLE)

    def show(self):
        if not SUPPORTED:
            return
        self._ensure_window()
        self._visible = True
        self.window.deiconify()
        self._sync_geometry()

    def hide(self):
        self._visible = False
        if self.window is not None:
            self.window.withdraw()
