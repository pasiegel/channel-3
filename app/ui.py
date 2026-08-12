import tkinter as tk

from app import theme


class Screen(tk.Frame):
    """Base class for a full-window screen. Subclasses build widgets in
    __init__ and can override on_show()/on_hide() for lifecycle hooks."""

    def __init__(self, app):
        super().__init__(app, bg=theme.BG)
        self.app = app
        self._bound_keys = {}

    def bind_key(self, seq, handler):
        self._bound_keys[seq] = handler

    def on_show(self):
        root = self.winfo_toplevel()
        for seq, handler in self._bound_keys.items():
            root.bind(seq, handler)

    def on_hide(self):
        root = self.winfo_toplevel()
        for seq in self._bound_keys:
            root.unbind(seq)


class RetroListScreen(Screen):
    """A screen showing a title, a status/subtitle line, and a selectable
    list of items. Each item is (label, callback) or (label, callback, tag)."""

    def __init__(self, app, title, on_back=None, subtitle=""):
        super().__init__(app)
        self.title_text = title
        self.on_back = on_back

        header = tk.Frame(self, bg=theme.BG)
        header.pack(fill="x", padx=24, pady=(20, 4))
        tk.Label(
            header, text=f"▸ {title.upper()}", bg=theme.BG, fg=theme.ACCENT,
            font=theme.font(20, "bold"), anchor="w",
        ).pack(side="left")

        self.subtitle_label = tk.Label(
            self, text=subtitle.upper(), bg=theme.BG, fg=theme.FG_DIM,
            font=theme.font(11), anchor="w",
        )
        self.subtitle_label.pack(fill="x", padx=26, pady=(0, 10))

        list_frame = tk.Frame(self, bg=theme.BG)
        list_frame.pack(fill="both", expand=True, padx=24, pady=(0, 10))

        # No visible scrollbar (matches the original's clean look) -- the
        # Listbox still scrolls fine via arrow keys or the mouse wheel.
        self.listbox = tk.Listbox(
            list_frame,
            bg=theme.BG, fg=theme.FG,
            selectbackground=theme.SELECT_BG, selectforeground=theme.SELECT_FG,
            activestyle="none",
            font=theme.font(14),
            bd=0, highlightthickness=1, highlightbackground=theme.FG_DIM,
        )
        self.listbox.pack(fill="both", expand=True)

        self.footer = tk.Label(
            self, text="↑↓ MOVE   ENTER SELECT   ESC BACK",
            bg=theme.BG, fg=theme.FG_DIM, font=theme.font(10), anchor="w",
        )
        self.footer.pack(fill="x", padx=26, pady=(0, 14))

        self.listbox.bind("<Return>", lambda e: self._activate())
        self.listbox.bind("<Double-Button-1>", lambda e: self._activate())
        self.bind_key("<Escape>", self._handle_back)

        self._items = []

    def set_subtitle(self, text):
        self.subtitle_label.config(text=text.upper())

    def set_items(self, items):
        """items: list of (label, callback) tuples."""
        self._items = items
        self.listbox.delete(0, tk.END)
        for label, _cb in items:
            self.listbox.insert(tk.END, f"  {label.upper()}")
        if items:
            self.listbox.selection_set(0)
            self.listbox.activate(0)

    def _activate(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        _label, cb = self._items[sel[0]]
        if cb:
            cb()

    def _handle_back(self, event=None):
        if self.on_back:
            self.on_back()

    def on_show(self):
        super().on_show()
        self.listbox.focus_set()
