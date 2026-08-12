import threading
from tkinter import filedialog

import feedparser

from app import crypto
from app import dialogs
from app import scanlines
from app import theme
from app import updater
from app.settings_ui import SettingsRowScreen
from app.ui import RetroListScreen


class SettingsMenuScreen(RetroListScreen):
    def __init__(self, app, on_back, on_select_category):
        super().__init__(app, "SETTINGS", on_back=on_back)
        self.set_items([
            ("Local Files", lambda: on_select_category("local_files")),
            ("YouTube", lambda: on_select_category("youtube")),
            ("IPTV", lambda: on_select_category("iptv")),
            ("Weather", lambda: on_select_category("weather")),
            ("Jellyfin", lambda: on_select_category("jellyfin")),
            ("Player", lambda: on_select_category("player")),
            ("Updates", lambda: on_select_category("updates")),
        ])


class LocalFilesSettingsScreen(SettingsRowScreen):
    def __init__(self, app, on_back, on_manage_folders):
        super().__init__(app, "LOCAL FILES", on_back)
        cfg = self.app.config

        self.add_action(
            "Media Folders",
            lambda: f"{len(cfg.get('local_files', 'folders', default=[]))} FOLDER(S)",
            on_manage_folders,
        )
        self.add_cycle(
            "Loop Playback",
            [("ON", True), ("OFF", False)],
            lambda: cfg.get("local_files", "loop_playback", default=False),
            lambda v: cfg.set("local_files", "loop_playback", v),
        )
        self.add_cycle(
            "Resume Playback",
            [("ASK", "ask"), ("ON", "on"), ("OFF", "off")],
            lambda: cfg.get("local_files", "resume_playback", default="ask"),
            lambda v: cfg.set("local_files", "resume_playback", v),
        )

    def on_show(self):
        self.refresh_values()
        super().on_show()


class YouTubeSettingsScreen(SettingsRowScreen):
    def __init__(self, app, on_back, on_manage_feeds):
        super().__init__(app, "YOUTUBE", on_back)
        cfg = self.app.config

        self.add_action(
            "Channel Feeds",
            lambda: f"{len(cfg.get('youtube', 'feeds', default=[]))} FEED(S)",
            on_manage_feeds,
        )

    def on_show(self):
        self.refresh_values()
        super().on_show()


class IPTVSettingsScreen(SettingsRowScreen):
    def __init__(self, app, on_back):
        super().__init__(app, "IPTV", on_back)
        self.add_action("Playlist Source", self._source_display, self._edit_source)

    def _source_display(self):
        source = self.app.config.get("iptv", "source", default="")
        return source.upper() if source else "NOT SET"

    def _edit_source(self):
        current = self.app.config.get("iptv", "source", default="")
        new_val = dialogs.ask_text(
            self.app, "Playlist Source", initial=current,
            hint="A playlist URL, or a local .m3u/.m3u8 file path",
        )
        if new_val is not None and new_val.strip() != current:
            self.app.config.set("iptv", "source", new_val.strip())
        self.refresh_values()

    def on_show(self):
        self.refresh_values()
        super().on_show()


class WeatherSettingsScreen(SettingsRowScreen):
    def __init__(self, app, on_back):
        super().__init__(app, "WEATHER", on_back)
        self.add_action("City", self._city_display, self._edit_city)

    def _city_display(self):
        city = self.app.config.get("weather", "city", default="")
        return city.upper() if city else "NOT SET"

    def _edit_city(self):
        current = self.app.config.get("weather", "city", default="")
        new_city = dialogs.ask_text(self.app, "City", initial=current, hint="e.g. Grand Rapids")
        if new_city is not None and new_city.strip() != current:
            self.app.config.set("weather", "city", new_city.strip())
            self.app.config.set("weather", "lat", None)
            self.app.config.set("weather", "lon", None)
        self.refresh_values()

    def on_show(self):
        self.refresh_values()
        super().on_show()


class JellyfinSettingsScreen(SettingsRowScreen):
    def __init__(self, app, on_back):
        super().__init__(app, "JELLYFIN", on_back)
        self.add_action("Server URL", self._server_display, self._edit_server)
        self.add_action("Username", self._username_display, self._edit_username)
        self.add_action("Password", self._password_display, self._edit_password)

    def _server_display(self):
        url = self.app.config.get("jellyfin", "server_url", default="")
        return url.upper() if url else "NOT SET"

    def _edit_server(self):
        current = self.app.config.get("jellyfin", "server_url", default="")
        new_val = dialogs.ask_text(
            self.app, "Server URL", initial=current, hint="e.g. https://myserver.example.com:8096"
        )
        if new_val is not None and new_val.strip() != current:
            self.app.config.set("jellyfin", "server_url", new_val.strip())
            self.app.invalidate_jellyfin()
        self.refresh_values()

    def _username_display(self):
        username = self.app.config.get("jellyfin", "username", default="")
        return username.upper() if username else "NOT SET"

    def _edit_username(self):
        current = self.app.config.get("jellyfin", "username", default="")
        new_val = dialogs.ask_text(self.app, "Username", initial=current)
        if new_val is not None and new_val.strip() != current:
            self.app.config.set("jellyfin", "username", new_val.strip())
            self.app.invalidate_jellyfin()
        self.refresh_values()

    def _password_display(self):
        has_password = bool(self.app.config.get("jellyfin", "password", default=""))
        return "SAVED" if has_password else "NOT SET"

    def _edit_password(self):
        # Never pre-fill with the real (decrypted) password. Blank input = keep current.
        new_val = dialogs.ask_text(
            self.app, "Password", initial="", mask=True, hint="Leave blank to keep the current password"
        )
        if new_val:
            self.app.config.set("jellyfin", "password", crypto.encrypt(new_val))
            self.app.invalidate_jellyfin()
            if not crypto.IS_WINDOWS:
                self.app._show_toast("SAVED -- STORED AS PLAINTEXT ON THIS OS")
        self.refresh_values()

    def on_show(self):
        self.refresh_values()
        super().on_show()


class PlayerSettingsScreen(SettingsRowScreen):
    def __init__(self, app, on_back):
        super().__init__(app, "PLAYER", on_back)
        self.add_cycle(
            "Fullscreen",
            [("ON", True), ("OFF", False)],
            lambda: self.app.config.get("player", "fullscreen", default=False),
            self._set_fullscreen,
        )
        self.add_cycle(
            "UI Scanlines" if scanlines.SUPPORTED else "UI Scanlines (Windows Only)",
            [("ON", True), ("OFF", False)],
            lambda: self.app.config.get("player", "scanlines_ui", default=False),
            self._set_ui_scanlines,
        )
        self.add_cycle(
            "Video Scanlines",
            [("ON", True), ("OFF", False)],
            lambda: self.app.config.get("player", "scanlines_mpv", default=False),
            self._set_mpv_scanlines,
        )
        self.add_cycle(
            "Text Size",
            theme.TEXT_SCALE_OPTIONS,
            lambda: self.app.config.get("player", "text_scale", default=1.0),
            self._set_text_scale,
        )

    def _set_fullscreen(self, value):
        self.app.config.set("player", "fullscreen", value)
        self.app.apply_fullscreen(value)
        # The window itself goes fullscreen immediately, but text size
        # doesn't rescale to match until restart (see theme.TEXT_SCALE /
        # theme.compute_text_scale) -- flag that so it doesn't look like
        # fullscreen "didn't do anything" to text size.
        self.app._show_toast("RESTART TO MATCH TEXT SIZE TO FULLSCREEN")

    def _set_ui_scanlines(self, value):
        self.app.config.set("player", "scanlines_ui", value)
        self.app.apply_ui_scanlines(value)

    def _set_mpv_scanlines(self, value):
        self.app.config.set("player", "scanlines_mpv", value)

    def _set_text_scale(self, value):
        # Screens are built once and cached for the app's lifetime (see
        # App._get_screen), so an already-built screen's widgets keep
        # their current font size regardless -- this can't apply live.
        self.app.config.set("player", "text_scale", value)
        self.app._show_toast("TEXT SIZE CHANGED -- RESTART TO APPLY")

    def on_show(self):
        self.refresh_values()
        super().on_show()


class UpdatesSettingsScreen(SettingsRowScreen):
    def __init__(self, app, on_back):
        super().__init__(app, "UPDATES", on_back)
        self._checking = False
        self.add_action("yt-dlp Version", self._version_display, lambda: None)
        self.add_action("Check For Updates", "", self._check_for_updates)

    def _version_display(self):
        version = updater.get_current_version()
        return version if version else "UNKNOWN"

    def _check_for_updates(self):
        if self._checking:
            return
        self._checking = True
        self.set_subtitle("Checking for updates...")
        threading.Thread(target=self._check_thread, daemon=True).start()

    def _check_thread(self):
        try:
            current = updater.get_current_version()
            latest, download_url = updater.get_latest_release()
        except Exception as e:  # noqa: BLE001
            message = str(e)
            self.after(0, lambda: self._check_failed(message))
            return
        self.after(0, lambda: self._check_done(current, latest, download_url))

    def _check_failed(self, message):
        self._checking = False
        self.set_subtitle(f"Update check failed: {message}")

    def _check_done(self, current, latest, download_url):
        self._checking = False
        if not updater.is_newer(latest, current):
            self.set_subtitle(f"Up to date (v{current or latest})")
            return
        version_label = current or "unknown"
        if dialogs.ask_confirm(
            self.app, "Update Available",
            f"yt-dlp v{latest} is available (current: v{version_label}). Download and install now?",
        ):
            self.set_subtitle("Downloading update...")
            threading.Thread(target=self._download_thread, args=(download_url, latest), daemon=True).start()
        else:
            self.set_subtitle(f"Update available: v{latest} (not installed)")

    def _download_thread(self, download_url, latest):
        try:
            updater.download_and_install(download_url)
        except Exception as e:  # noqa: BLE001
            message = str(e)
            self.after(0, lambda: self._download_failed(message))
            return
        self.after(0, lambda: self._download_done(latest))

    def _download_failed(self, message):
        self.set_subtitle(f"Update failed: {message}")

    def _download_done(self, latest):
        self.set_subtitle(f"Updated to v{latest}")
        self.refresh_values()

    def on_show(self):
        self.refresh_values()
        super().on_show()


class FolderManagerScreen(RetroListScreen):
    def __init__(self, app, on_back):
        super().__init__(app, "MEDIA FOLDERS", on_back=on_back)

    def on_show(self):
        self.refresh()
        super().on_show()

    def refresh(self):
        folders = self.app.config.get("local_files", "folders", default=[])
        items = [(folder, self._make_remove(folder)) for folder in folders]
        items.append(("+ ADD FOLDER", self._add_folder))
        self.set_items(items)

    def _make_remove(self, folder):
        def _remove():
            if dialogs.ask_confirm(self.app, "Remove Folder", f"Remove {folder} from media folders?"):
                folders = [f for f in self.app.config.get("local_files", "folders", default=[]) if f != folder]
                self.app.config.set("local_files", "folders", folders)
            self.refresh()
        return _remove

    def _add_folder(self):
        path = filedialog.askdirectory()
        if path:
            folders = self.app.config.get("local_files", "folders", default=[])
            if path not in folders:
                folders.append(path)
                self.app.config.set("local_files", "folders", folders)
        self.refresh()


class FeedManagerScreen(RetroListScreen):
    def __init__(self, app, on_back):
        super().__init__(app, "YOUTUBE FEEDS", on_back=on_back)

    def on_show(self):
        self.refresh()
        super().on_show()

    def refresh(self):
        feeds = self.app.config.get("youtube", "feeds", default=[])
        items = [(feed.get("name", "?"), self._make_remove(feed)) for feed in feeds]
        items.append(("+ ADD FEED", self._add_feed))
        self.set_items(items)

    def _make_remove(self, feed):
        def _remove():
            name = feed.get("name", "?")
            if dialogs.ask_confirm(self.app, "Remove Feed", f"Remove '{name}' from subscriptions?"):
                feeds = [
                    f for f in self.app.config.get("youtube", "feeds", default=[])
                    if f.get("url") != feed.get("url")
                ]
                self.app.config.set("youtube", "feeds", feeds)
            self.refresh()
        return _remove

    def _add_feed(self):
        url = dialogs.ask_text(
            self.app, "Feed URL", hint="https://www.youtube.com/feeds/videos.xml?channel_id=UC..."
        )
        if not url:
            return
        url = url.strip()
        self.set_subtitle("Checking channel name...")
        threading.Thread(target=self._detect_feed_name, args=(url,), daemon=True).start()

    def _detect_feed_name(self, url):
        detected_name = ""
        try:
            parsed = feedparser.parse(url)
            detected_name = (parsed.feed.get("title") or "").strip()
        except Exception:  # noqa: BLE001
            detected_name = ""
        self.after(0, lambda: self._confirm_feed_name(url, detected_name))

    def _confirm_feed_name(self, url, detected_name):
        # Pre-filling with the real channel name (read from the feed itself,
        # not typed by hand) is what prevents the name field from ending up
        # as a pasted-in URL by mistake -- the user usually just confirms.
        hint = "" if detected_name else "Could not auto-detect a channel name -- enter one manually"
        name = dialogs.ask_text(self.app, "Channel Name", initial=detected_name, hint=hint)
        if name:
            feeds = self.app.config.get("youtube", "feeds", default=[])
            feeds.append({"name": name.strip(), "url": url})
            self.app.config.set("youtube", "feeds", feeds)
        self.refresh()
