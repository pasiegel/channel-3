import threading

import requests

from app import crypto
from app.keyboard_ui import OnScreenKeyboard
from app.ui import RetroListScreen

CLIENT_NAME = "Channel 3"
CLIENT_VERSION = "0.1.0"


class JellyfinError(Exception):
    pass


class JellyfinClient:
    def __init__(self, server_url, device_id):
        self.server_url = server_url.rstrip("/")
        self.device_id = device_id
        self.token = None
        self.user_id = None

    def _auth_header(self, token=None):
        header = (
            f'MediaBrowser Client="{CLIENT_NAME}", Device="Python", '
            f'DeviceId="{self.device_id}", Version="{CLIENT_VERSION}"'
        )
        if token:
            header += f', Token="{token}"'
        return header

    def login(self, username, password):
        resp = requests.post(
            f"{self.server_url}/Users/AuthenticateByName",
            headers={"X-Emby-Authorization": self._auth_header(), "Content-Type": "application/json"},
            json={"Username": username, "Pw": password},
            timeout=10,
        )
        if resp.status_code != 200:
            raise JellyfinError(f"Login failed ({resp.status_code}): {resp.text[:200]}")
        data = resp.json()
        self.token = data["AccessToken"]
        self.user_id = data["User"]["Id"]

    def _headers(self):
        return {"X-Emby-Authorization": self._auth_header(self.token), "X-Emby-Token": self.token}

    def get_views(self):
        resp = requests.get(
            f"{self.server_url}/Users/{self.user_id}/Views", headers=self._headers(), timeout=10
        )
        resp.raise_for_status()
        return resp.json().get("Items", [])

    def get_items(self, parent_id):
        resp = requests.get(
            f"{self.server_url}/Users/{self.user_id}/Items",
            headers=self._headers(),
            params={"ParentId": parent_id, "SortBy": "SortName", "SortOrder": "Ascending"},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json().get("Items", [])

    def search(self, query, limit=50):
        """Server-side search across the whole library (not just the
        current folder), matching how Jellyfin's own clients search.

        IncludeItemTypes matters a lot here, not just for relevance: an
        unfiltered Recursive search can scan every item in every library
        (audio tracks, images, etc.) and take 15+ seconds on a large
        server -- restricting to browsable/playable video types brought a
        real test server from timing out to ~3s.
        """
        resp = requests.get(
            f"{self.server_url}/Users/{self.user_id}/Items",
            headers=self._headers(),
            params={
                "searchTerm": query,
                "Recursive": "true",
                "IncludeItemTypes": "Movie,Series,Season,Episode,BoxSet,MusicVideo,Video",
                "Limit": limit,
                "SortBy": "SortName",
                "SortOrder": "Ascending",
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json().get("Items", [])

    def stream_url(self, item_id):
        return f"{self.server_url}/Videos/{item_id}/stream?static=true&api_key={self.token}"


class JellyfinScreen(RetroListScreen):
    def __init__(self, app, on_back, on_play):
        super().__init__(app, "JELLYFIN", on_back=on_back)
        self.on_play = on_play
        self.client = None
        self.path_stack = []  # list of (id or None, name)
        self._loading = False
        self._searching = False
        self._default_footer_text = self.footer.cget("text")
        self._normal_escape = self._bound_keys["<Escape>"]

        list_frame = self.listbox.master
        self.keyboard = OnScreenKeyboard(self, on_change=lambda text: None, on_done=self._on_search_done)
        self.keyboard.pack(fill="x", padx=24, pady=(0, 10), before=list_frame)
        self.keyboard.pack_forget()

    def on_show(self):
        self._ensure_connected()
        super().on_show()

    def _ensure_connected(self):
        cfg = self.app.config
        server_url = cfg.get("jellyfin", "server_url", default="")
        username = cfg.get("jellyfin", "username", default="")
        password = crypto.decrypt(cfg.get("jellyfin", "password", default=""))

        if not server_url or not username:
            self.set_subtitle("Not configured")
            self.set_items([("Set server URL / username / password in Settings.", None)])
            return

        if self.client is None:
            device_id = cfg.get("jellyfin", "device_id")
            self.client = JellyfinClient(server_url, device_id)
            self.set_subtitle("Connecting...")
            self.set_items([])
            threading.Thread(
                target=self._login_and_browse, args=(username, password), daemon=True
            ).start()
            return

        self._browse_current()

    def _login_and_browse(self, username, password):
        try:
            self.client.login(username, password)
        except (JellyfinError, requests.RequestException) as e:
            self.client = None
            # Capture the formatted message now -- "except ... as e" unbinds
            # e when this block exits, but self.after() doesn't run the
            # lambda until later, so closing over e directly would raise
            # NameError instead of showing the actual login error (see the
            # same fix already applied in weather.py::_fetch).
            message = f"Login failed: {e}"
            self.after(0, lambda: self._show_error(message))
            return
        self.after(0, self._browse_current)

    def _browse_current(self):
        self.set_subtitle("Loading...")
        threading.Thread(target=self._load_items, daemon=True).start()

    def _load_items(self):
        try:
            if not self.path_stack:
                items = self.client.get_views()
            else:
                parent_id, _name = self.path_stack[-1]
                items = self.client.get_items(parent_id)
        except requests.RequestException as e:
            # See _login_and_browse above for why the message is captured
            # into a plain variable before the deferred lambda.
            message = f"Error: {e}"
            self.after(0, lambda: self._show_error(message))
            return
        self.after(0, lambda: self._show_items(items))

    def _show_error(self, message):
        self.set_subtitle("Error")
        self.set_items([("[ .. back ]", self._go_up if self.path_stack else None), (message, None)])

    def _show_items(self, items):
        breadcrumb = " / ".join(name for _id, name in self.path_stack) or "Libraries"
        self.set_subtitle(breadcrumb)

        entries = []
        if not self.path_stack:
            entries.append(("[ SEARCH LIBRARY ]", self._enter_search_mode))
        else:
            entries.append(("[ .. up ]", self._go_up))

        for item in items:
            name = item.get("Name", "Untitled")
            is_folder = item.get("IsFolder", False) or item.get("Type") in (
                "CollectionFolder", "Folder", "Series", "Season", "BoxSet"
            )
            if is_folder:
                entries.append((f"[DIR]  {name}", self._make_open(item["Id"], name)))
            else:
                entries.append((name, self._make_play(item["Id"], name)))

        if not items:
            entries.append(("(empty)", None))

        self.set_items(entries)

    def _make_open(self, item_id, name):
        def _open():
            self.path_stack.append((item_id, name))
            self._browse_current()
        return _open

    def _go_up(self):
        if self.path_stack:
            self.path_stack.pop()
        self._browse_current()

    def _make_play(self, item_id, name):
        def _play():
            self.on_play(self.client.stream_url(item_id), name, return_to=self)
        return _play

    # -- on-screen keyboard search ------------------------------------------
    def _enter_search_mode(self):
        self._searching = True
        self.listbox.pack_forget()
        self.keyboard.reset("")
        self.keyboard.pack(fill="x", padx=24, pady=(0, 10), before=self.listbox.master)
        self.footer.config(text="TYPE OR USE ARROWS   ENTER TYPE/SEARCH   ESC CANCEL")

        root = self.winfo_toplevel()
        root.bind("<Up>", lambda e: self.keyboard.move(-1, 0))
        root.bind("<Down>", lambda e: self.keyboard.move(1, 0))
        root.bind("<Left>", lambda e: self.keyboard.move(0, -1))
        root.bind("<Right>", lambda e: self.keyboard.move(0, 1))
        root.bind("<Return>", lambda e: self.keyboard.activate())
        root.bind("<Escape>", lambda e: self._exit_search_mode())
        root.bind("<BackSpace>", lambda e: self.keyboard.backspace())
        root.bind("<Key>", self._handle_typed_key)
        self.focus_set()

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
        self.listbox.focus_set()

    def _on_search_done(self, text):
        query = text.strip()
        self._exit_search_mode()
        if not query:
            self._browse_current()
            return
        self.set_subtitle(f"Searching for \"{query}\"...")
        self.set_items([])
        threading.Thread(target=self._run_search, args=(query,), daemon=True).start()

    def _run_search(self, query):
        try:
            results = self.client.search(query)
        except requests.RequestException as e:
            # See _login_and_browse above for why the message is captured
            # into a plain variable before the deferred lambda.
            message = f"Search error: {e}"
            self.after(0, lambda: self._show_error(message))
            return
        self.after(0, lambda: self._show_search_results(query, results))

    def _show_search_results(self, query, results):
        self.set_subtitle(f"{len(results)} result(s) for \"{query}\"")
        entries = [("[ .. back to libraries ]", self._clear_search)]
        for item in results:
            name = item.get("Name", "Untitled")
            is_folder = item.get("IsFolder", False) or item.get("Type") in (
                "CollectionFolder", "Folder", "Series", "Season", "BoxSet"
            )
            if is_folder:
                entries.append((f"[DIR]  {name}", self._make_open(item["Id"], name)))
            else:
                entries.append((name, self._make_play(item["Id"], name)))
        if not results:
            entries.append(("No matches found.", None))
        self.set_items(entries)

    def _clear_search(self):
        self.path_stack = []
        self._browse_current()
