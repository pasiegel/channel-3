import tkinter as tk

from app import theme
from app.ui import Screen


class SettingsRowScreen(Screen):
    """A settings screen styled after the original 240-MP: a breadcrumb
    header ("SETTINGS | CATEGORY"), and a vertical list of rows that are
    either a "<VALUE>" cycled with Left/Right (applied+saved immediately,
    no separate Save step) or an action row ("...  >") that Enter activates
    (e.g. to open a sub-list or a text-edit dialog)."""

    def __init__(self, app, category, on_back):
        super().__init__(app)
        self.on_back = on_back

        header = tk.Frame(self, bg=theme.BG)
        header.pack(fill="x", padx=24, pady=(20, 14))
        tk.Label(
            header, text=f"⚙ SETTINGS | {category.upper()}", bg=theme.BG, fg=theme.ACCENT,
            font=theme.font(18, "bold"), anchor="w",
        ).pack(side="left")

        self.rows_frame = tk.Frame(self, bg=theme.BG)
        self.rows_frame.pack(fill="both", expand=True, padx=24)

        self.footer = tk.Label(
            self, text="[ESC]:BACK  [▲▼]:NAVIGATE  [◄►]:CHANGE  [ENTER]:SELECT",
            bg=theme.BG, fg=theme.FG_DIM, font=theme.font(10), anchor="w",
        )
        self.footer.pack(fill="x", padx=26, pady=(6, 14))

        self.bind_key("<Escape>", lambda e: self.on_back())
        self.bind_key("<Up>", lambda e: self._move(-1))
        self.bind_key("<Down>", lambda e: self._move(1))
        self.bind_key("<Left>", lambda e: self._change(-1))
        self.bind_key("<Right>", lambda e: self._change(1))
        self.bind_key("<Return>", lambda e: self._activate())

        self._rows = []       # row descriptors
        self._row_widgets = []  # (frame, label_widget, value_widget)
        self._selected = 0

    # -- building rows ----------------------------------------------------
    def add_cycle(self, label, options, get_value, set_value):
        """options: list of (display_text, value). get_value()/set_value(v)
        read/write the underlying setting; the change is applied and saved
        immediately when the user presses Left/Right/Enter."""
        self._rows.append({
            "kind": "cycle", "label": label, "options": options,
            "get": get_value, "set": set_value,
        })
        self._render_row(self._rows[-1])

    def add_action(self, label, value_text, command):
        """value_text: str or zero-arg callable returning the current
        right-aligned hint text. command: called when the row is activated."""
        self._rows.append({"kind": "action", "label": label, "value_text": value_text, "command": command})
        self._render_row(self._rows[-1])

    def refresh_values(self):
        """Re-read all row values (e.g. after returning from a sub-screen
        that changed something) and redraw."""
        for row, (_frame, _lbl, value_widget) in zip(self._rows, self._row_widgets):
            value_widget.config(text=self._value_display(row))
        self._highlight()

    def _value_display(self, row):
        if row["kind"] == "cycle":
            current = row["get"]()
            for display, value in row["options"]:
                if value == current:
                    return f"◄ {display} ►"
            return f"◄ {current} ►"
        value_text = row["value_text"]
        value_text = value_text() if callable(value_text) else value_text
        return f"{value_text}   ►"

    def _render_row(self, row):
        frame = tk.Frame(self.rows_frame, bg=theme.BG)
        frame.pack(fill="x", pady=1)
        label_widget = tk.Label(
            frame, text=f"  {row['label'].upper()}", bg=theme.BG, fg=theme.FG,
            font=theme.font(13), anchor="w",
        )
        label_widget.pack(side="left", fill="x", expand=True, pady=6)
        value_widget = tk.Label(
            frame, text=self._value_display(row), bg=theme.BG, fg=theme.FG,
            font=theme.font(13), anchor="e",
        )
        value_widget.pack(side="right", padx=(0, 8))
        self._row_widgets.append((frame, label_widget, value_widget))

    # -- navigation ---------------------------------------------------------
    def _highlight(self):
        for i, (frame, label_widget, value_widget) in enumerate(self._row_widgets):
            bg = theme.SELECT_BG if i == self._selected else theme.BG
            fg = theme.SELECT_FG if i == self._selected else theme.FG
            frame.config(bg=bg)
            label_widget.config(bg=bg, fg=fg)
            value_widget.config(bg=bg, fg=fg)

    def _move(self, delta):
        if not self._rows:
            return
        self._selected = max(0, min(len(self._rows) - 1, self._selected + delta))
        self._highlight()

    def _change(self, delta):
        if not self._rows:
            return
        row = self._rows[self._selected]
        if row["kind"] != "cycle":
            return
        options = row["options"]
        current = row["get"]()
        idx = next((i for i, (_d, v) in enumerate(options) if v == current), 0)
        idx = (idx + delta) % len(options)
        row["set"](options[idx][1])
        self.refresh_values()

    def _activate(self):
        if not self._rows:
            return
        row = self._rows[self._selected]
        if row["kind"] == "action":
            row["command"]()
        elif row["kind"] == "cycle":
            self._change(1)

    def on_show(self):
        super().on_show()
        self._highlight()
