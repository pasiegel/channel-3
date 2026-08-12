import os
import sys
import tkinter as tk
from tkinter import messagebox

from app import font_bootstrap
font_bootstrap.load_bundled_fonts()  # must run before any Tk root is created

from app import theme
from app import screenshot
from app.config import config
from app.paths import LIB_DIR, BASE_DIR
from app import player as player_module
from app.player import PlayerView
from app.scanlines import ScanlineOverlay
from app.ui import RetroListScreen
from app.modules.local_files import LocalFilesScreen
from app.modules.youtube import YouTubeScreen
from app.modules.iptv import IPTVScreen
from app.modules.weather import WeatherScreen
from app.modules.jellyfin import JellyfinScreen
from app.modules.test_pattern import TestPatternScreen
from app.modules.settings import (
    SettingsMenuScreen,
    LocalFilesSettingsScreen,
    YouTubeSettingsScreen,
    IPTVSettingsScreen,
    WeatherSettingsScreen,
    JellyfinSettingsScreen,
    PlayerSettingsScreen,
    UpdatesSettingsScreen,
    FolderManagerScreen,
    FeedManagerScreen,
)


SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshots")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.config_obj = config  # avoid clashing with tk's own .config()/.configure()
        # Must happen before any widget that calls theme.font() is built --
        # PlayerView (a few lines below) is the earliest one. Fullscreen
        # gets an extra screen-relative boost on top of the user's manual
        # preset (see theme.compute_text_scale) -- winfo_screenwidth() is
        # the physical display's resolution, available immediately even
        # before this window has its own geometry set.
        theme.TEXT_SCALE = theme.compute_text_scale(
            preset_scale=config.get("player", "text_scale", default=1.0),
            fullscreen=config.get("player", "fullscreen", default=False),
            screen_width=self.winfo_screenwidth(),
        )
        self.title("Channel 3")
        self.configure(bg=theme.BG)
        self._apply_icon()

        width = config.get("player", "window_width", default=960)
        height = config.get("player", "window_height", default=720)
        self.geometry(f"{width}x{height}")
        self.minsize(640, 480)

        self._current_screen = None
        self._screens = {}

        self.player_view = PlayerView(self, on_back=self._return_from_player)
        self._return_target = None

        self.scanline_overlay = ScanlineOverlay(self)

        self._toast_label = None
        self._toast_job = None
        self.bind_all("<F12>", self._take_screenshot)

        self._build_main_menu()
        self._show_test_pattern()
        self.apply_fullscreen(config.get("player", "fullscreen", default=False))

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def apply_fullscreen(self, enabled):
        self.attributes("-fullscreen", bool(enabled))

    def _take_screenshot(self, event=None):
        """F12, bound app-wide: grabs the current window contents (menus,
        settings, or the mpv-embedded player -- ImageGrab reads real
        composited screen pixels, so it works over mpv's video the same as
        everything else) and saves it as a timestamped PNG, for pulling
        documentation/README screenshots without external tooling.

        ImageGrab reads whatever is actually on screen at this window's
        coordinates, so if another window were covering us at capture time
        it would end up in the shot instead -- force ourselves to the
        foreground first and give Windows' compositor a moment to actually
        redraw us there before grabbing."""
        self.lift()
        self.focus_force()
        self.after(80, self._do_take_screenshot)

    def _do_take_screenshot(self):
        try:
            path = screenshot.capture(self, SCREENSHOT_DIR)
        except Exception as e:  # noqa: BLE001
            self._show_toast(f"SCREENSHOT FAILED: {e}")
            return
        self._show_toast(f"SCREENSHOT SAVED  {os.path.basename(path)}")

    def _show_toast(self, text):
        """Small app-wide notification label, docked top-right, that shows
        briefly then hides itself -- used for feedback (like screenshots)
        that isn't tied to any one screen, unlike the player's own
        [STATE]-title overlay."""
        if self._toast_label is None:
            self._toast_label = tk.Label(
                self, text="", bg="black", fg=theme.ACCENT,
                font=theme.font(11), padx=10, pady=4,
            )
        self._toast_label.config(text=text.upper())
        self._toast_label.place(relx=1.0, rely=0.0, anchor="ne", x=-8, y=8)
        self._toast_label.lift()
        if self._toast_job is not None:
            self.after_cancel(self._toast_job)
        self._toast_job = self.after(1800, self._hide_toast)

    def _hide_toast(self):
        if self._toast_label is not None:
            self._toast_label.place_forget()
        self._toast_job = None

    def _show_test_pattern(self):
        # Skip during automated smoke tests so they aren't slowed down by
        # a fixed multi-second wait every run.
        if os.environ.get("MP240_SMOKE_TEST") or os.environ.get("MP240_SMOKE_TEST_DEEP"):
            self.show_screen("main_menu")
            return
        screen = TestPatternScreen(self, on_done=lambda: self.show_screen("main_menu"))
        screen.show()

    def apply_ui_scanlines(self, enabled=None):
        """Shows/hides the scanline overlay over the current UI screen.
        Never shown over the video player -- that gets its own mpv shader
        instead. Call with no args to just re-sync to the saved setting
        (e.g. after switching screens)."""
        if enabled is None:
            enabled = self.config.get("player", "scanlines_ui", default=False)
        if enabled and self._current_screen is not None:
            self.scanline_overlay.show()
        else:
            self.scanline_overlay.hide()

    def _apply_icon(self):
        # Replaces Tk's default feather-icon in the window titlebar with the
        # app's own icon. iconphoto() (unlike iconbitmap(), which on
        # Windows wants a native .ico and on Linux/Mac wants a legacy .xbm)
        # is the one Tk API that actually works the same way on all three
        # platforms, as long as it's handed a PhotoImage -- Pillow (now a
        # real runtime dependency, for the F12 screenshot feature) opens
        # the bundled .ico directly, no separate per-platform icon asset
        # needed.
        icon_path = os.path.join(LIB_DIR, "app_icon.ico")
        if not os.path.isfile(icon_path):
            return
        try:
            from PIL import Image, ImageTk
            image = Image.open(icon_path)
            self._icon_image = ImageTk.PhotoImage(image)  # keep a reference; Tk needs it kept alive
            self.iconphoto(True, self._icon_image)
        except Exception:
            pass

    # convenience so module screens can read/write config via self.app.config
    @property
    def config(self):
        return self.config_obj

    def _build_main_menu(self):
        menu = RetroListScreen(self, "Channel 3", on_back=None, subtitle="Powered by mpv")
        menu.set_items([
            ("Local Files", lambda: self.show_screen("local_files")),
            ("YouTube", lambda: self.show_screen("youtube")),
            ("IPTV", lambda: self.show_screen("iptv")),
            ("Weather", lambda: self.show_screen("weather")),
            ("Jellyfin", lambda: self.show_screen("jellyfin")),
            ("Settings", lambda: self.show_screen("settings")),
            ("Exit", self._on_close),
        ])
        self._screens["main_menu"] = menu
        menu.place(relx=0, rely=0, relwidth=1, relheight=1)

    def _get_screen(self, name):
        if name in self._screens:
            return self._screens[name]

        if name == "local_files":
            screen = LocalFilesScreen(self, on_back=lambda: self.show_screen("main_menu"), on_play=self.play)
        elif name == "youtube":
            screen = YouTubeScreen(self, on_back=lambda: self.show_screen("main_menu"), on_play=self.play)
        elif name == "iptv":
            screen = IPTVScreen(self, on_back=lambda: self.show_screen("main_menu"), on_play=self.play)
        elif name == "weather":
            screen = WeatherScreen(self, on_back=lambda: self.show_screen("main_menu"))
        elif name == "jellyfin":
            screen = JellyfinScreen(self, on_back=lambda: self.show_screen("main_menu"), on_play=self.play)
        elif name == "settings":
            screen = SettingsMenuScreen(
                self, on_back=lambda: self.show_screen("main_menu"),
                on_select_category=lambda cat: self.show_screen(f"settings_{cat}"),
            )
        elif name == "settings_local_files":
            screen = LocalFilesSettingsScreen(
                self, on_back=lambda: self.show_screen("settings"),
                on_manage_folders=lambda: self.show_screen("settings_folders"),
            )
        elif name == "settings_youtube":
            screen = YouTubeSettingsScreen(
                self, on_back=lambda: self.show_screen("settings"),
                on_manage_feeds=lambda: self.show_screen("settings_feeds"),
            )
        elif name == "settings_iptv":
            screen = IPTVSettingsScreen(self, on_back=lambda: self.show_screen("settings"))
        elif name == "settings_weather":
            screen = WeatherSettingsScreen(self, on_back=lambda: self.show_screen("settings"))
        elif name == "settings_jellyfin":
            screen = JellyfinSettingsScreen(self, on_back=lambda: self.show_screen("settings"))
        elif name == "settings_player":
            screen = PlayerSettingsScreen(self, on_back=lambda: self.show_screen("settings"))
        elif name == "settings_updates":
            screen = UpdatesSettingsScreen(self, on_back=lambda: self.show_screen("settings"))
        elif name == "settings_folders":
            screen = FolderManagerScreen(self, on_back=lambda: self.show_screen("settings_local_files"))
        elif name == "settings_feeds":
            screen = FeedManagerScreen(self, on_back=lambda: self.show_screen("settings_youtube"))
        else:
            raise ValueError(f"Unknown screen: {name}")

        screen.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._screens[name] = screen
        return screen

    def invalidate_jellyfin(self):
        """Called whenever Jellyfin credentials change in Settings, so the
        next visit to the Jellyfin screen reconnects instead of reusing a
        client authenticated with the old credentials."""
        jf = self._screens.get("jellyfin")
        if jf is not None:
            jf.client = None
            jf.path_stack = []

    def show_screen(self, name):
        screen = self._get_screen(name)
        if self._current_screen is not None and self._current_screen is not screen:
            self._current_screen.on_hide()
        self.player_view.place_forget()
        screen.tkraise()
        screen.on_show()
        self._current_screen = screen
        self.apply_ui_scanlines()

    def play(self, url, title, return_to, resume_key=None, start_position=None, loop=False,
              channel_list=None, channel_index=None):
        self._return_target = return_to
        if self._current_screen is not None:
            self._current_screen.on_hide()
        self.scanline_overlay.hide()  # never over video -- mpv gets its own shader
        self.player_view.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.player_view.tkraise()
        self.player_view.play(
            url, title, resume_key=resume_key, start_position=start_position, loop=loop,
            channel_list=channel_list, channel_index=channel_index,
        )
        self._current_screen = None

    def _return_from_player(self):
        target = self._return_target or self._screens.get("main_menu")
        self.player_view.place_forget()
        self.show_screen_obj(target)

    def show_screen_obj(self, screen):
        for name, s in self._screens.items():
            if s is screen:
                self.show_screen(name)
                return
        self.show_screen("main_menu")

    def _on_close(self):
        try:
            self.player_view.close(on_done=self.destroy)
        except Exception:
            self.destroy()


_SMOKE_SCREENS = [
    "local_files", "youtube", "iptv", "weather", "jellyfin",
    "settings", "settings_local_files", "settings_youtube", "settings_iptv",
    "settings_weather", "settings_jellyfin", "settings_player", "settings_updates",
    "settings_folders", "settings_feeds",
    "main_menu",
]


def _run_smoke_test(app, deep=False):
    """Cycle every screen once and quit. Triggered by MP240_SMOKE_TEST=1 so a
    built exe can be sanity-checked non-interactively (no display driving).

    With deep=True (MP240_SMOKE_TEST_DEEP=1), also actually plays a video
    (path from MP240_TEST_VIDEO) via mpv and fetches weather (city from
    MP240_TEST_CITY) via requests+certifi -- this catches packaging bugs
    (bad DLL path, missing certifi bundle) that mere screen construction
    would miss.
    """
    errors = []

    def cycle():
        for name in _SMOKE_SCREENS:
            try:
                app.show_screen(name)
                app.update()
            except Exception as e:  # noqa: BLE001
                errors.append(f"{name}: {e!r}")
        if deep:
            app.after(300, deep_checks)
        else:
            app.after(300, app._on_close)

    def deep_checks():
        video = os.environ.get("MP240_TEST_VIDEO")
        if video:
            try:
                app.show_screen("local_files")
                app.play(video, "smoke-test-video", return_to=app._screens["local_files"])
                app.update()
            except Exception as e:  # noqa: BLE001
                errors.append(f"play(): {e!r}")
        app.after(2000, check_playback)

    def check_playback():
        if os.environ.get("MP240_TEST_VIDEO"):
            try:
                pos = app.player_view._mpv.time_pos
                if not pos or pos <= 0:
                    errors.append(f"playback: time_pos did not advance ({pos!r})")
                else:
                    print(f"playback OK, time_pos={pos:.2f}")
            except Exception as e:  # noqa: BLE001
                errors.append(f"playback check: {e!r}")
            app.player_view.close()
        city = os.environ.get("MP240_TEST_CITY")
        if city:
            app.config.set("weather", "city", city)
        app.show_screen("weather")
        app.after(6000, check_weather)

    def check_weather():
        try:
            ws = app._screens["weather"]
            text = ws.current_label.cget("text")
            if "ERROR" in text or not text or text == "LOADING...":
                errors.append(f"weather: unexpected result: {text!r}")
            else:
                print(f"weather OK: {text!r}")
        except Exception as e:  # noqa: BLE001
            errors.append(f"weather check: {e!r}")
        app.after(300, app._on_close)

    app.after(300, cycle)
    app.mainloop()

    if errors:
        print("SMOKE TEST FAILED:", errors)
        sys.exit(1)
    print("SMOKE TEST PASSED")


def run():
    if player_module.MPV_IMPORT_ERROR is not None:
        # import mpv failed (most commonly: libmpv isn't installed/
        # discoverable on this system) -- caught at import time in
        # player.py so we get a real window here instead of a bare
        # traceback with no visible console (as on Steam Deck's Game
        # Mode). Nothing in the app works without a video engine, so
        # there's no reasonable degraded mode to fall back into --
        # show the diagnosis and exit rather than launch a menu that
        # can only ever fail to play anything.
        error_root = tk.Tk()
        error_root.withdraw()
        messagebox.showerror(
            "Channel 3 -- Missing Video Engine",
            "Channel 3 can't find libmpv, the video engine it needs to "
            f"play anything.\n\n{player_module.mpv_missing_help()}\n\n"
            f"Details: {player_module.MPV_IMPORT_ERROR}",
        )
        error_root.destroy()
        sys.exit(1)

    app = App()
    if os.environ.get("MP240_SMOKE_TEST_DEEP") == "1":
        _run_smoke_test(app, deep=True)
    elif os.environ.get("MP240_SMOKE_TEST") == "1":
        _run_smoke_test(app, deep=False)
    else:
        app.mainloop()


if __name__ == "__main__":
    run()
