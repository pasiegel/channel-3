import re
import threading

import requests

from app.keyboard_ui import OnScreenKeyboard
from app.ui import RetroListScreen

EXTINF_RE = re.compile(r'#EXTINF:(?P<duration>-?\d+)\s*(?P<attrs>.*?),(?P<name>.*)$')
ATTR_RE = re.compile(r'(\S+?)="([^"]*)"')


def parse_m3u(text):
    """Parse extended M3U text into channel dicts: {name, url, chno, group}.
    `chno` is an int from the tvg-chno attribute if present, else None (to
    be filled in by assign_channel_numbers)."""
    channels = []
    pending = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#EXTM3U"):
            continue
        if line.startswith("#EXTINF"):
            match = EXTINF_RE.match(line)
            if not match:
                pending = None
                continue
            attrs = dict(ATTR_RE.findall(match.group("attrs") or ""))
            raw_chno = attrs.get("tvg-chno") or attrs.get("tvg-channel-number")
            chno = int(raw_chno) if raw_chno and raw_chno.strip().isdigit() else None
            pending = {
                "name": match.group("name").strip() or "Unnamed Channel",
                "chno": chno,
                "group": attrs.get("group-title", "").strip(),
            }
        elif line.startswith("#"):
            continue  # other directives (#EXTGRP, #EXTVLCOPT, ...) -- ignored
        else:
            if pending is not None:
                pending["url"] = line
                channels.append(pending)
                pending = None
    return channels


def assign_channel_numbers(channels):
    """Fill in missing chno with the next free sequential integer (skipping
    numbers already claimed by tvg-chno), then sort by chno in place."""
    used = {c["chno"] for c in channels if c["chno"] is not None}
    next_number = 1
    for channel in channels:
        if channel["chno"] is None:
            while next_number in used:
                next_number += 1
            channel["chno"] = next_number
            used.add(next_number)
    channels.sort(key=lambda c: c["chno"])
    return channels


class IPTVScreen(RetroListScreen):
    DIGIT_TIMEOUT_MS = 1500

    def __init__(self, app, on_back, on_play):
        super().__init__(app, "IPTV", on_back=on_back)
        self.on_play = on_play
        self._channels = []      # all loaded channels
        self._displayed = []     # currently shown (search-filtered or all)
        self._search_query = ""
        self._digit_buffer = ""
        self._digit_job = None
        self._searching = False
        self._default_footer_text = self.footer.cget("text")

        for digit in "0123456789":
            self.bind_key(digit, self._make_digit_handler(digit))
        # Escape means "back" normally, but while searching it means
        # "cancel search" -- override per-mode in _enter/_exit_search_mode.
        self._normal_escape = self._bound_keys["<Escape>"]

        list_frame = self.listbox.master
        self.keyboard = OnScreenKeyboard(self, on_change=self._on_search_change, on_done=self._on_search_done)
        self.keyboard.pack(fill="x", padx=24, pady=(0, 10), before=list_frame)
        self.keyboard.pack_forget()

    def on_show(self):
        self.refresh()
        super().on_show()

    def refresh(self):
        source = self.app.config.get("iptv", "source", default="")
        if not source:
            self.set_subtitle("Not configured")
            self.set_items([("No playlist source configured. Set one in Settings.", None)])
            return
        self.set_subtitle("Loading playlist...")
        self.set_items([])
        threading.Thread(target=self._load, args=(source,), daemon=True).start()

    def _load(self, source):
        try:
            if source.lower().startswith(("http://", "https://")):
                resp = requests.get(source, timeout=15)
                resp.raise_for_status()
                text = resp.text
            else:
                with open(source, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read()
            channels = assign_channel_numbers(parse_m3u(text))
        except Exception as e:  # noqa: BLE001
            # Capture the message now -- "except ... as e" unbinds e when
            # this block exits, but the lambda passed to self.after()
            # doesn't run until later, so closing over e directly raises
            # NameError instead of showing the actual error.
            message = str(e)
            self.after(0, lambda: self._show_error(message))
            return
        self.after(0, lambda: self._show_channels(channels))

    def _show_error(self, message):
        self.set_subtitle("Error loading playlist")
        self.set_items([(f"Error: {message}", None)])

    def _show_channels(self, channels):
        self._channels = channels
        self._search_query = ""
        self._render_list()

    def _matching_channels(self):
        if not self._search_query:
            return self._channels
        query = self._search_query.lower()
        return [c for c in self._channels if query in c["name"].lower()]

    def _render_list(self):
        self._displayed = self._matching_channels()

        if not self._channels:
            self.set_subtitle("0 channels found")
            self.set_items([("No channels found in playlist.", None)])
            return

        items = [("[ SEARCH CHANNELS ]", self._enter_search_mode)]
        if self._search_query:
            items.append((f"[ CLEAR SEARCH: \"{self._search_query}\" ]", self._clear_search))

        if not self._displayed:
            self.set_subtitle(f"0 of {len(self._channels)} channel(s) match")
            self.set_items(items)
            return

        count_text = (
            f"{len(self._channels)} channel(s)"
            if not self._search_query
            else f"{len(self._displayed)} of {len(self._channels)} channel(s) match"
        )
        self.set_subtitle(f"{count_text}  —  type a number to jump")
        items += [(f"{c['chno']:>4}  {c['name']}", self._make_play(c)) for c in self._displayed]
        self.set_items(items)

    def _make_play(self, channel):
        def _play():
            self.on_play(
                channel["url"], channel["name"], return_to=self,
                channel_list=self._displayed, channel_index=self._displayed.index(channel),
            )
        return _play

    def _clear_search(self):
        self._search_query = ""
        self._render_list()

    # -- on-screen keyboard search -----------------------------------------
    def _enter_search_mode(self):
        self._searching = True
        self.listbox.pack_forget()
        self.keyboard.reset(self._search_query)
        self.keyboard.pack(fill="x", padx=24, pady=(0, 10), before=self.listbox.master)
        self.footer.config(text="TYPE OR USE ARROWS   ENTER TYPE/NEXT LINE   ESC CANCEL")

        root = self.winfo_toplevel()
        root.bind("<Up>", lambda e: self.keyboard.move(-1, 0))
        root.bind("<Down>", lambda e: self.keyboard.move(1, 0))
        root.bind("<Left>", lambda e: self.keyboard.move(0, -1))
        root.bind("<Right>", lambda e: self.keyboard.move(0, 1))
        root.bind("<Return>", lambda e: self.keyboard.activate())
        root.bind("<Escape>", lambda e: self._exit_search_mode())
        root.bind("<BackSpace>", lambda e: self.keyboard.backspace())
        root.bind("<Key>", self._handle_typed_key)
        # The digit-jump bindings (literal "0".."9") are more specific than
        # <Key> and would otherwise shadow it, so typed digits wouldn't
        # reach the search box at all -- unbind them for the duration.
        for digit in "0123456789":
            root.unbind(digit)
        self.focus_set()
        self._update_search_count()

    def _handle_typed_key(self, event):
        char = event.char
        if char and char.isprintable():
            self.keyboard.type_char(char.upper())

    def _exit_search_mode(self):
        self._searching = False
        self.keyboard.pack_forget()
        self.listbox.pack(fill="both", expand=True)
        self.footer.config(text=self._default_footer_text)

        root = self.winfo_toplevel()
        for seq in ("<Up>", "<Down>", "<Left>", "<Right>", "<Return>", "<BackSpace>", "<Key>"):
            root.unbind(seq)
        root.bind("<Escape>", self._normal_escape)
        for digit in "0123456789":
            root.bind(digit, self._bound_keys[digit])

        self._render_list()
        self.listbox.focus_set()

    def _on_search_change(self, text):
        self._search_query = text
        self._update_search_count()

    def _on_search_done(self, text):
        self._search_query = text
        self._exit_search_mode()

    def _update_search_count(self):
        matches = len(self._matching_channels())
        self.keyboard.query_label.config(
            text=f"SEARCH: {self.keyboard.text}_   ({matches} MATCH{'ES' if matches != 1 else ''})"
        )

    # -- direct channel-number entry, like a TV remote ---------------------
    def _make_digit_handler(self, digit):
        def _handler(event=None):
            if self._searching or not self._displayed:
                return
            self._digit_buffer += digit
            self.set_subtitle(f"CHANNEL: {self._digit_buffer}_")
            self._jump_to_buffer()
            if self._digit_job:
                self.after_cancel(self._digit_job)
            self._digit_job = self.after(self.DIGIT_TIMEOUT_MS, self._reset_digit_buffer)
        return _handler

    def _jump_to_buffer(self):
        target = int(self._digit_buffer)
        # +1 offset: list index 0 is always the "[ SEARCH CHANNELS ]" row.
        offset = 2 if self._search_query else 1
        idx = next((i for i, c in enumerate(self._displayed) if c["chno"] == target), None)
        if idx is None:
            idx = next((i for i, c in enumerate(self._displayed) if c["chno"] > target), None)
        if idx is not None:
            list_idx = idx + offset
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(list_idx)
            self.listbox.activate(list_idx)
            self.listbox.see(list_idx)

    def _reset_digit_buffer(self):
        self._digit_buffer = ""
        self._digit_job = None
        if self._displayed:
            self._render_list()
