import tkinter as tk

from app import theme
from app.keyboard_ui import OnScreenKeyboard


def _center_over(parent, dialog):
    dialog.update_idletasks()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    dw, dh = dialog.winfo_width(), dialog.winfo_height()
    dialog.geometry(f"+{px + (pw - dw) // 2}+{py + (ph - dh) // 2}")


def format_hms(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def ask_resume(parent, title, position_seconds):
    """Modal Yes/No dialog: 'Resume TITLE from HH:MM:SS?'
    Returns True to resume, False to start over."""
    result = {"resume": False}

    dialog = tk.Toplevel(parent)
    dialog.title("RESUME PLAYBACK")
    dialog.configure(bg=theme.BG)
    dialog.resizable(False, False)
    dialog.transient(parent)

    tk.Label(
        dialog, text="▸ RESUME PLAYBACK?", bg=theme.BG, fg=theme.ACCENT,
        font=theme.font(16, "bold"), anchor="w",
    ).pack(padx=24, pady=(20, 8), anchor="w")

    tk.Label(
        dialog, text=title.upper(), bg=theme.BG, fg=theme.FG,
        font=theme.font(12), anchor="w", wraplength=360, justify="left",
    ).pack(padx=24, anchor="w")

    tk.Label(
        dialog, text=f"SAVED POSITION: {format_hms(position_seconds)}",
        bg=theme.BG, fg=theme.FG_DIM, font=theme.font(10), anchor="w",
    ).pack(padx=24, pady=(4, 16), anchor="w")

    btn_row = tk.Frame(dialog, bg=theme.BG)
    btn_row.pack(padx=24, pady=(0, 20), anchor="w")

    def choose(resume):
        result["resume"] = resume
        dialog.destroy()

    resume_btn = tk.Button(
        btn_row, text="  RESUME (ENTER)  ", command=lambda: choose(True),
        bg=theme.SELECT_BG, fg=theme.SELECT_FG, font=theme.font(11, "bold"),
        relief="flat", activebackground=theme.FG_DIM,
    )
    resume_btn.pack(side="left", padx=(0, 8))

    tk.Button(
        btn_row, text="  START OVER (ESC)  ", command=lambda: choose(False),
        bg=theme.BG, fg=theme.FG_DIM, font=theme.font(11),
        relief="flat", highlightthickness=1, highlightbackground=theme.FG_DIM,
        activebackground=theme.SELECT_BG,
    ).pack(side="left")

    dialog.bind("<Return>", lambda e: choose(True))
    dialog.bind("<Escape>", lambda e: choose(False))

    _center_over(parent, dialog)

    resume_btn.focus_set()
    dialog.grab_set()
    parent.wait_window(dialog)
    return result["resume"]


def ask_text(parent, prompt, initial="", mask=False, hint=""):
    """Modal text-entry dialog, driven by the same on-screen keyboard used
    for Jellyfin library search (arrow keys + Enter, no physical keyboard
    required -- typing on one still works too). Returns the entered string,
    or None if cancelled (Escape). DONE with an empty field returns "" so
    editing a value can't accidentally save it blank."""
    result = {"value": None}

    dialog = tk.Toplevel(parent)
    dialog.title(prompt.upper())
    dialog.configure(bg=theme.BG)
    dialog.resizable(False, False)
    dialog.transient(parent)

    tk.Label(
        dialog, text=f"▸ {prompt.upper()}", bg=theme.BG, fg=theme.ACCENT,
        font=theme.font(16, "bold"), anchor="w",
    ).pack(padx=24, pady=(20, 8), anchor="w")

    if hint:
        tk.Label(
            dialog, text=hint, bg=theme.BG, fg=theme.FG_DIM,
            font=theme.font(9), anchor="w",
        ).pack(padx=24, anchor="w")

    def confirm(value):
        result["value"] = value
        dialog.destroy()

    def cancel(event=None):
        dialog.destroy()

    keyboard = OnScreenKeyboard(
        dialog, on_change=lambda text: None, on_done=confirm,
        prompt=prompt.upper(), mask=mask,
    )
    keyboard.pack(padx=24, pady=(8, 4), anchor="w")
    keyboard.reset(initial)

    tk.Label(
        dialog, text="TYPE OR USE ARROWS/ENTER   SHIFT=CASE   ESC CANCEL",
        bg=theme.BG, fg=theme.FG_DIM, font=theme.font(9), anchor="w",
    ).pack(padx=24, pady=(0, 16), anchor="w")

    def handle_typed_key(event):
        char = event.char
        if char and char.isprintable():
            keyboard.type_char(char)

    dialog.bind("<Up>", lambda e: keyboard.move(-1, 0))
    dialog.bind("<Down>", lambda e: keyboard.move(1, 0))
    dialog.bind("<Left>", lambda e: keyboard.move(0, -1))
    dialog.bind("<Right>", lambda e: keyboard.move(0, 1))
    dialog.bind("<Return>", lambda e: keyboard.activate())
    dialog.bind("<BackSpace>", lambda e: keyboard.backspace())
    dialog.bind("<Key>", handle_typed_key)
    dialog.bind("<Escape>", cancel)
    dialog.protocol("WM_DELETE_WINDOW", cancel)

    _center_over(parent, dialog)

    dialog.focus_set()
    dialog.grab_set()
    parent.wait_window(dialog)
    return result["value"]


def ask_confirm(parent, title, message):
    """Modal Yes/No confirmation. Returns True/False."""
    result = {"ok": False}

    dialog = tk.Toplevel(parent)
    dialog.title(title.upper())
    dialog.configure(bg=theme.BG)
    dialog.resizable(False, False)
    dialog.transient(parent)

    tk.Label(
        dialog, text=f"▸ {title.upper()}", bg=theme.BG, fg=theme.ACCENT,
        font=theme.font(16, "bold"), anchor="w",
    ).pack(padx=24, pady=(20, 8), anchor="w")

    tk.Label(
        dialog, text=message.upper(), bg=theme.BG, fg=theme.FG,
        font=theme.font(11), anchor="w", wraplength=360, justify="left",
    ).pack(padx=24, pady=(0, 16), anchor="w")

    btn_row = tk.Frame(dialog, bg=theme.BG)
    btn_row.pack(padx=24, pady=(0, 20), anchor="w")

    def choose(ok):
        result["ok"] = ok
        dialog.destroy()

    yes_btn = tk.Button(
        btn_row, text="  YES (ENTER)  ", command=lambda: choose(True),
        bg=theme.SELECT_BG, fg=theme.SELECT_FG, font=theme.font(11, "bold"),
        relief="flat", activebackground=theme.FG_DIM,
    )
    yes_btn.pack(side="left", padx=(0, 8))

    tk.Button(
        btn_row, text="  NO (ESC)  ", command=lambda: choose(False),
        bg=theme.BG, fg=theme.FG_DIM, font=theme.font(11),
        relief="flat", highlightthickness=1, highlightbackground=theme.FG_DIM,
        activebackground=theme.SELECT_BG,
    ).pack(side="left")

    dialog.bind("<Return>", lambda e: choose(True))
    dialog.bind("<Escape>", lambda e: choose(False))

    _center_over(parent, dialog)

    yes_btn.focus_set()
    dialog.grab_set()
    parent.wait_window(dialog)
    return result["ok"]
