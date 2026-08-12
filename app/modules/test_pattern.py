import threading
import tkinter as tk

from app import theme

BAR_COLORS = ["#FFFFFF", "#FFFF00", "#00FFFF", "#00FF00", "#FF00FF", "#FF0000", "#0000FF"]
DISPLAY_MS = 3500
TONE_FREQUENCY = 1000
TONE_DURATION_MS = 400


class TestPatternScreen(tk.Frame):
    """A brief color-bar-and-tone screen shown once at app startup, like
    the color/sound test patterns broadcasters used to run before a
    channel's programming started -- a nod to the "Channel 3" name."""

    def __init__(self, app, on_done):
        super().__init__(app, bg="black")
        self.app = app
        self.on_done = on_done
        self._dismissed = False
        self._timer = None

        bars = tk.Frame(self, bg="black")
        bars.pack(fill="both", expand=True)
        for color in BAR_COLORS:
            tk.Frame(bars, bg=color).pack(side="left", fill="both", expand=True)

        caption = tk.Label(
            self, text="CHANNEL 3  --  TEST PATTERN  --  PRESS ANY KEY TO SKIP",
            bg="black", fg="white", font=theme.font(12, "bold"), pady=10,
        )
        caption.pack(side="bottom", fill="x")

        self.bind_all("<Key>", self._skip)

    def show(self):
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.tkraise()
        threading.Thread(target=self._play_tone, daemon=True).start()
        self._timer = self.after(DISPLAY_MS, self._skip)

    def _play_tone(self):
        # winsound is stdlib but Windows-only -- silently skip the tone on
        # Linux/Mac (color bars still show), rather than adding a second
        # audio backend just for a decorative startup beep.
        try:
            import winsound
            winsound.Beep(TONE_FREQUENCY, TONE_DURATION_MS)
        except Exception:
            pass

    def _skip(self, event=None):
        if self._dismissed:
            return
        self._dismissed = True
        if self._timer is not None:
            self.after_cancel(self._timer)
        self.unbind_all("<Key>")
        self.place_forget()
        self.on_done()
