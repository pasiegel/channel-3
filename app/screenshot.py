import os
import time

from PIL import ImageGrab


def capture(root, out_dir, name=None):
    """Grabs the app window's current on-screen pixels (client area only, no
    OS title bar) and saves it as a timestamped PNG in out_dir.

    Uses PIL's ImageGrab.grab(bbox=...), which captures the real composited
    desktop pixels for that screen region -- this works correctly even over
    mpv's embedded video surface (which Tkinter itself can't draw over or
    read from, since mpv renders directly to its own child HWND rather than
    through Tk's widget system). Returns the saved path.
    """
    os.makedirs(out_dir, exist_ok=True)
    x = root.winfo_rootx()
    y = root.winfo_rooty()
    w = root.winfo_width()
    h = root.winfo_height()
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    suffix = f"_{name}" if name else ""
    filename = f"channel3_{timestamp}{suffix}.png"
    path = os.path.join(out_dir, filename)
    image = ImageGrab.grab(bbox=(x, y, x + w, y + h))
    image.save(path)
    return path
