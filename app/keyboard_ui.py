import tkinter as tk

from app import theme


class OnScreenKeyboard(tk.Frame):
    """A remote-control-friendly keyboard (letters, digits, and the URL/path
    symbols . : / - _ @): arrow keys move a highlighted cell, Enter presses
    it. No physical keyboard needed to drive it, though typing on one works
    too via the host screen's own key bindings calling into
    move()/activate()/type_char()."""

    ROWS = [
        list("ABCDEFG"),
        list("HIJKLMN"),
        list("OPQRSTU"),
        list("VWXYZ") + ["SPACE", "BKSP"],
        list("1234567890"),
        list(".:/-_@") + ["SHIFT"],
        ["CLEAR", "DONE"],
    ]

    def __init__(self, parent, on_change, on_done, prompt="SEARCH", mask=False):
        super().__init__(parent, bg=theme.BG)
        self.on_change = on_change
        self.on_done = on_done
        self.prompt = prompt
        self.mask = mask
        self.text = ""
        self._row = 0
        self._col = 0
        self._shift = True  # letters type uppercase until SHIFT is toggled off

        self.query_label = tk.Label(
            self, text="", bg=theme.BG, fg=theme.ACCENT,
            font=theme.font(14, "bold"), anchor="w",
        )
        self.query_label.pack(fill="x", pady=(0, 8))

        grid_frame = tk.Frame(self, bg=theme.BG)
        grid_frame.pack(anchor="w")

        self._key_widgets = []
        for row_keys in self.ROWS:
            row_frame = tk.Frame(grid_frame, bg=theme.BG)
            row_frame.pack(anchor="w", pady=1)
            row_widgets = []
            for key in row_keys:
                width = 8 if len(key) > 1 else 3
                lbl = tk.Label(
                    row_frame, text=key, bg=theme.BG, fg=theme.FG,
                    font=theme.font(13, "bold"), width=width,
                    relief="flat", padx=2, pady=4,
                    highlightthickness=1, highlightbackground=theme.BG,
                )
                lbl.pack(side="left", padx=2)
                lbl.bind("<Button-1>", self._make_click_handler(key))
                row_widgets.append(lbl)
            self._key_widgets.append(row_widgets)

    def _make_click_handler(self, key):
        def _handler(event=None):
            for r, row in enumerate(self.ROWS):
                if key in row:
                    self._row, self._col = r, row.index(key)
                    break
            self._highlight()
            self.activate()
        return _handler

    def reset(self, initial_text=""):
        self.text = initial_text
        self._row = 0
        self._col = 0
        if not self._shift:
            self._shift = True
            self._apply_shift_case()
        self._update_query_label()
        self._highlight()

    def _update_query_label(self):
        shown = "*" * len(self.text) if self.mask else self.text
        self.query_label.config(text=f"{self.prompt}: {shown}_")

    def _highlight(self):
        for r, row_widgets in enumerate(self._key_widgets):
            for c, widget in enumerate(row_widgets):
                selected = (r == self._row and c == self._col)
                bg = theme.SELECT_BG if selected else theme.BG
                fg = theme.SELECT_FG if selected else theme.FG
                widget.config(bg=bg, fg=fg, highlightbackground=bg)

    def move(self, drow, dcol):
        if drow != 0:
            new_row = max(0, min(len(self.ROWS) - 1, self._row + drow))
            new_col = min(self._col, len(self.ROWS[new_row]) - 1)
        else:
            new_row = self._row
            row_len = len(self.ROWS[new_row])
            new_col = (self._col + dcol) % row_len
        self._row, self._col = new_row, new_col
        self._highlight()

    def activate(self):
        key = self.ROWS[self._row][self._col]
        if key == "SPACE":
            self.type_char(" ")
        elif key == "BKSP":
            self.backspace()
        elif key == "CLEAR":
            self.clear()
        elif key == "SHIFT":
            self.toggle_shift()
        elif key == "DONE":
            self.on_done(self.text)
        elif key.isalpha():
            self.type_char(key if self._shift else key.lower())
        else:
            self.type_char(key)

    def toggle_shift(self):
        self._shift = not self._shift
        self._apply_shift_case()

    def _apply_shift_case(self):
        for r, row_widgets in enumerate(self._key_widgets):
            for c, widget in enumerate(row_widgets):
                key = self.ROWS[r][c]
                if len(key) == 1 and key.isalpha():
                    widget.config(text=key if self._shift else key.lower())

    def type_char(self, char):
        """Appends a character typed on a physical keyboard -- independent
        of the on-screen grid cursor, so typing works without navigating
        to each letter first."""
        self.text += char
        self._update_query_label()
        self.on_change(self.text)

    def backspace(self):
        self.text = self.text[:-1]
        self._update_query_label()
        self.on_change(self.text)

    def clear(self):
        self.text = ""
        self._update_query_label()
        self.on_change(self.text)
