import math
import os
import sys
import threading
import time
import tkinter as tk

from app import mpv_bootstrap  # noqa: F401  (must run before `import mpv`)
try:
    import mpv
    MPV_IMPORT_ERROR = None
except OSError as e:
    # Most commonly: libmpv isn't installed/discoverable on this system.
    # Windows always ships its own libmpv-2.dll (see mpv_bootstrap.py) so
    # this shouldn't happen there; on Linux it depends on a system package
    # that isn't available on every distro (e.g. Steam Deck's SteamOS,
    # which has no package manager available by default). Caught here
    # rather than left to crash at import time -- main.run() checks
    # MPV_IMPORT_ERROR before building any window, so the app can show a
    # real error dialog instead of a bare traceback with no visible
    # console (as on Steam Deck's Game Mode).
    mpv = None
    MPV_IMPORT_ERROR = e

from app import theme
from app.paths import LIB_DIR

SCANLINE_SHADER_PATH = os.path.join(LIB_DIR, "scanline.glsl")


def mpv_missing_help():
    """Platform-tailored instructions for installing libmpv, shown when
    MPV_IMPORT_ERROR is set. Only meaningful to call in that case."""
    if not sys.platform.startswith("linux"):
        return "Try reinstalling mpv, or re-downloading Channel 3."

    try:
        with open("/etc/os-release", encoding="utf-8") as f:
            os_release = f.read().lower()
    except OSError:
        os_release = ""

    if "steamos" in os_release:
        return (
            "This looks like SteamOS (Steam Deck). SteamOS has no package "
            "manager available by default, so mpv has to be installed by "
            "hand:\n"
            "  1. Switch to Desktop Mode.\n"
            "  2. Open a terminal (Konsole) and run:\n"
            "       sudo steamos-readonly disable\n"
            "       sudo pacman -Sy mpv\n"
            "       sudo steamos-readonly enable\n"
            "  3. Relaunch Channel 3.\n"
            "(Re-enabling steamos-readonly afterward keeps the OS eligible "
            "for normal SteamOS updates.)"
        )
    return (
        "Install mpv's shared library for your distro, then relaunch "
        "Channel 3:\n"
        "  Debian/Ubuntu:  sudo apt install libmpv2\n"
        "  Fedora:         sudo dnf install mpv-libs\n"
        "  Arch:           sudo pacman -S mpv"
    )


class PlayerView(tk.Frame):
    """Embeds an mpv window inside a Tkinter frame and plays a single URL/path."""

    OVERLAY_HOLD_MS = 2500   # how long the [STATE] title stays fully visible
    OVERLAY_FADE_MS = 600    # duration of the fade-to-invisible animation
    OVERLAY_FADE_STEPS = 15
    RESUME_SAVE_INTERVAL_MS = 5000
    RESUME_MIN_SECONDS = 10  # don't bother saving/offering resume this close to the start

    def __init__(self, parent, on_back):
        super().__init__(parent, bg="black")
        self.on_back = on_back
        self._mpv = None
        self._current_title = ""
        self._overlay_job = None
        self._resume_key = None
        self._resume_job = None
        self._channel_list = None
        self._channel_index = None
        self._aspect_index = 0

        self.video_container = tk.Frame(self, bg="black")
        self.video_container.pack(fill="both", expand=True)

        self.status_bar = tk.Label(
            self, text="", anchor="w", bg="black", fg=theme.ACCENT,
            font=theme.font(11), padx=8, pady=2,
        )
        self.status_bar.pack(fill="x", side="bottom")

        # Up/Down change channel (like a TV remote's CH+/CH-) when playing
        # from an IPTV channel list; they're a no-op otherwise. Volume
        # lives on +/- instead (both the top-row and numpad keys) since
        # that freed up Up/Down for channel switching.
        self._key_bindings = {
            "<Escape>": self._handle_escape,
            "<space>": lambda e: self.toggle_pause(),
            "<Left>": lambda e: self.seek(-5),
            "<Right>": lambda e: self.seek(5),
            "<Up>": lambda e: self._change_channel(1),
            "<Down>": lambda e: self._change_channel(-1),
            "<plus>": lambda e: self.change_volume(5),
            "<equal>": lambda e: self.change_volume(5),
            "<KP_Add>": lambda e: self.change_volume(5),
            "<minus>": lambda e: self.change_volume(-5),
            "<KP_Subtract>": lambda e: self.change_volume(-5),
            "a": lambda e: self._cycle_audio(),
            "A": lambda e: self._cycle_audio(),
            "c": lambda e: self._cycle_aspect(),
            "C": lambda e: self._cycle_aspect(),
            "s": lambda e: self._cycle_subtitle(),
            "S": lambda e: self._cycle_subtitle(),
        }
        self._bound = False

    def activate(self):
        """Call when this view becomes visible to grab playback keys."""
        if self._bound:
            return
        root = self.winfo_toplevel()
        for seq, handler in self._key_bindings.items():
            root.bind(seq, handler)
        self._bound = True

    def deactivate(self):
        if not self._bound:
            return
        root = self.winfo_toplevel()
        for seq in self._key_bindings:
            root.unbind(seq)
        self._bound = False

    def _handle_escape(self, event=None):
        self.close()
        self.deactivate()
        if self.on_back:
            self.on_back()

    @staticmethod
    def _osc_theme_opts():
        """mpv's built-in on-screen controller (osc.lua) exposes its colors
        as script-opts -- retint them toward our blue/cyan palette instead
        of mpv's stock white-on-black look."""
        colors = {
            "background_color": theme.BG,
            "timecode_color": theme.ACCENT,
            "title_color": theme.ACCENT,
            "time_pos_color": theme.ACCENT,
            "time_pos_outline_color": theme.BG,
            "buttons_color": theme.ACCENT,
            "top_buttons_color": theme.ACCENT,
            "small_buttonsL_color": theme.ACCENT,
            "small_buttonsR_color": theme.ACCENT,
            "held_element_color": theme.FG_DIM,
        }
        return ",".join(f"osc-{key}={value}" for key, value in colors.items())

    def _ensure_mpv(self):
        if self._mpv is not None:
            return
        self.update_idletasks()
        wid = self.video_container.winfo_id()
        self._mpv = mpv.MPV(
            wid=str(wid),
            input_default_bindings=True,
            input_vo_keyboard=False,
            osc=True,
            ytdl=True,
            keep_open=True,
            script_opts=self._osc_theme_opts(),
            log_handler=lambda level, prefix, text: None,
        )

        @self._mpv.property_observer("pause")
        def _pause_obs(_name, value):
            self._refresh_status()

        @self._mpv.event_callback("end-file")
        def _end_file(event):
            self._clear_resume_position()
            self._refresh_status(ended=True)

    def _refresh_status(self, ended=False):
        try:
            paused = self._mpv.pause
        except Exception:
            paused = False
        state = "ENDED" if ended else ("PAUSE" if paused else "PLAY")
        self.status_bar.config(text=f"[{state}]  {self._current_title.upper()}")
        self._show_overlay_then_fade()

    def _show_overlay_then_fade(self):
        """Show the [STATE] title bar at full brightness, then fade it out
        after a short hold -- so it doesn't sit on screen forever. Any
        state change (play start, pause/resume) re-triggers this, which
        both re-shows it and restarts the hold+fade timer."""
        self._cancel_overlay_fade()
        if not self.status_bar.winfo_ismapped():
            self.status_bar.pack(fill="x", side="bottom")
        self.status_bar.config(fg=theme.ACCENT)
        self._overlay_job = self.after(self.OVERLAY_HOLD_MS, self._fade_overlay_step, 0)

    def _fade_overlay_step(self, step):
        if step >= self.OVERLAY_FADE_STEPS:
            self.status_bar.pack_forget()
            self._overlay_job = None
            return
        color = theme.lerp_color(theme.ACCENT, "#000000", step / self.OVERLAY_FADE_STEPS)
        self.status_bar.config(fg=color)
        step_delay = self.OVERLAY_FADE_MS // self.OVERLAY_FADE_STEPS
        self._overlay_job = self.after(step_delay, self._fade_overlay_step, step + 1)

    def _cancel_overlay_fade(self):
        if self._overlay_job is not None:
            try:
                self.after_cancel(self._overlay_job)
            except Exception:
                pass
            self._overlay_job = None

    def play(self, url, title=None, resume_key=None, start_position=None, loop=False,
              channel_list=None, channel_index=None):
        """resume_key: opaque id (e.g. file path) under which to periodically
        save playback position in config, for later resume -- None disables
        tracking (used for YouTube/Jellyfin streams, which aren't tracked).
        start_position: seconds to start playback at (for resuming).
        loop: loop this file indefinitely via mpv's own loop-file.
        channel_list/channel_index: the ordered IPTV channel list and this
        item's position in it, enabling Up/Down channel-surfing; leave as
        None for non-channel playback (local files, YouTube, Jellyfin)."""
        self.activate()
        self._ensure_mpv()
        self._apply_mpv_scanlines(self.master.config.get("player", "scanlines_mpv", default=False))
        self._cancel_resume_tracking()
        self._current_title = title or url
        self._resume_key = resume_key
        self._channel_list = channel_list
        self._channel_index = channel_index
        self._aspect_index = 0
        try:
            self._mpv.video_aspect_override = "-1"
            self._mpv.video_zoom = 0
        except Exception:
            pass
        self._show_overlay_then_fade()
        self.status_bar.config(text=f"[LOADING]  {self._current_title.upper()}")

        load_opts = {}
        if start_position:
            load_opts["start"] = start_position
        if loop:
            load_opts["loop_file"] = "inf"
        self._mpv.loadfile(url, **load_opts)

        self.after(300, self._refresh_status)
        if resume_key:
            self._schedule_resume_save()

    def _change_channel(self, direction):
        if not self._channel_list or self._channel_index is None:
            return
        new_index = (self._channel_index + direction) % len(self._channel_list)
        channel = self._channel_list[new_index]
        self.play(
            channel["url"], f"{channel['chno']}  {channel['name']}",
            channel_list=self._channel_list, channel_index=new_index,
        )

    def _schedule_resume_save(self):
        self._resume_job = self.after(self.RESUME_SAVE_INTERVAL_MS, self._resume_save_tick)

    def _resume_save_tick(self):
        if self._mpv is not None and self._resume_key:
            try:
                pos = self._mpv.time_pos
            except Exception:
                pos = None
            if pos and pos > self.RESUME_MIN_SECONDS:
                self.master.config.set("resume_positions", self._resume_key, pos)
        self._schedule_resume_save()

    def _cancel_resume_tracking(self):
        if self._resume_job is not None:
            try:
                self.after_cancel(self._resume_job)
            except Exception:
                pass
            self._resume_job = None
        self._resume_key = None

    def _clear_resume_position(self):
        if self._resume_key:
            positions = self.master.config.get("resume_positions", default={})
            if self._resume_key in positions:
                del positions[self._resume_key]
                self.master.config.save()

    def _show_mode_overlay(self, text):
        self.status_bar.config(text=text)
        self._show_overlay_then_fade()

    def _cycle_audio(self):
        """Cycles to the next audio track via a keyboard shortcut instead of
        relying on mpv's built-in OSC audio button, whose click target can
        disappear in mpv's responsive layout at narrower window widths.

        Cycles only among real audio tracks -- mpv's own `cycle audio`
        command also passes through a "no audio" (aid=False) state, which
        isn't useful here and would just look like a broken/blank track.
        """
        if self._mpv is None:
            return
        try:
            tracks = [t for t in self._mpv.track_list if t.get("type") == "audio"]
        except Exception:
            tracks = []
        if not tracks:
            self._show_mode_overlay("[AUDIO]  NO AUDIO TRACKS")
            return
        current_aid = self._mpv.aid
        index = next((i for i, t in enumerate(tracks) if t.get("id") == current_aid), -1)
        next_track = tracks[(index + 1) % len(tracks)]
        self._mpv.aid = next_track["id"]
        self.after(150, self._show_audio_status)

    def _show_audio_status(self):
        try:
            tracks = [t for t in self._mpv.track_list if t.get("type") == "audio"]
            aid = self._mpv.aid
        except Exception:
            tracks, aid = [], None

        if not tracks:
            self._show_mode_overlay("[AUDIO]  NO AUDIO TRACKS")
            return

        index = next((i for i, t in enumerate(tracks) if t.get("id") == aid), None)
        if index is None:
            self._show_mode_overlay("[AUDIO]  OFF")
            return

        position = f"{index + 1}/{len(tracks)}"
        metadata = tracks[index].get("metadata") or {}
        label = metadata.get("name") or metadata.get("title") or tracks[index].get("lang") or f"TRACK {aid}"
        self._show_mode_overlay(f"[AUDIO]  {position}  {label.upper()}")

    def _cycle_subtitle(self):
        """Cycles subtitle tracks with a keyboard shortcut, same rationale
        as _cycle_audio(). Unlike audio, "off" is a normal, commonly
        wanted state here, so the cycle deliberately includes it:
        OFF -> track 1 -> track 2 -> ... -> OFF."""
        if self._mpv is None:
            return
        try:
            tracks = [t for t in self._mpv.track_list if t.get("type") == "sub"]
        except Exception:
            tracks = []
        if not tracks:
            self._show_mode_overlay("[SUBTITLE]  NO SUBTITLE TRACKS")
            return

        ids = [None] + [t["id"] for t in tracks]
        current_sid = self._mpv.sid or None
        index = ids.index(current_sid) if current_sid in ids else 0
        next_id = ids[(index + 1) % len(ids)]
        self._mpv.sid = next_id if next_id is not None else False
        self.after(150, self._show_subtitle_status)

    def _show_subtitle_status(self):
        try:
            tracks = [t for t in self._mpv.track_list if t.get("type") == "sub"]
            sid = self._mpv.sid or None
        except Exception:
            tracks, sid = [], None

        if sid is None:
            self._show_mode_overlay("[SUBTITLE]  OFF")
            return

        index = next((i for i, t in enumerate(tracks) if t.get("id") == sid), None)
        if index is None:
            self._show_mode_overlay("[SUBTITLE]  OFF")
            return

        position = f"{index + 1}/{len(tracks)}"
        metadata = tracks[index].get("metadata") or {}
        label = metadata.get("name") or metadata.get("title") or tracks[index].get("lang") or f"TRACK {sid}"
        self._show_mode_overlay(f"[SUBTITLE]  {position}  {label.upper()}")

    ASPECT_MODES = ["ORIGINAL", "STRETCH", "4:3", "4:3 CROP", "16:9"]

    def _cycle_aspect(self):
        if self._mpv is None:
            return
        self._aspect_index = (self._aspect_index + 1) % len(self.ASPECT_MODES)
        mode = self.ASPECT_MODES[self._aspect_index]
        try:
            if mode == "4:3 CROP":
                # Keep the source's true aspect (no stretching) but zoom in
                # until its width matches a 4:3 frame, cropping off the
                # sides -- video_zoom is a log2 scale factor applied around
                # center after mpv's normal aspect-fit.
                self._mpv.video_aspect_override = "-1"
                # video_params['aspect'] reflects whatever aspect-override is
                # currently active (including one set moments ago, before
                # mpv has reprocessed a frame), so it can't be trusted here.
                # 'w'/'h' are the decoder's raw pixel dimensions and aren't
                # affected by aspect-override, so use those instead.
                params = self._mpv.video_params or {}
                w, h = params.get("w"), params.get("h")
                source_aspect = (w / h) if w and h else None
                zoom = max(0.0, math.log2(source_aspect / (4 / 3))) if source_aspect else 0.0
                self._mpv.video_zoom = zoom
            else:
                self._mpv.video_zoom = 0
                if mode == "ORIGINAL":
                    self._mpv.video_aspect_override = "-1"
                elif mode == "STRETCH":
                    width = self.video_container.winfo_width()
                    height = self.video_container.winfo_height()
                    if height > 0:
                        self._mpv.video_aspect_override = f"{width}/{height}"
                else:
                    self._mpv.video_aspect_override = mode
        except Exception:
            pass
        self._show_mode_overlay(f"[ASPECT]  {mode}")

    def _apply_mpv_scanlines(self, enabled):
        """glsl-shaders is a live-settable mpv property (not just an
        init-time option), so this can run on every play() call and pick
        up whatever the current setting is, without needing to recreate
        the mpv instance or restart the app."""
        if self._mpv is None:
            return
        try:
            self._mpv.glsl_shaders = [SCANLINE_SHADER_PATH] if enabled else []
        except Exception:
            pass

    def toggle_pause(self):
        if self._mpv is None:
            return
        self._mpv.pause = not self._mpv.pause

    def seek(self, seconds):
        if self._mpv is None:
            return
        try:
            self._mpv.seek(seconds, reference="relative")
        except Exception:
            pass

    def change_volume(self, delta):
        if self._mpv is None:
            return
        try:
            self._mpv.volume = max(0, min(100, self._mpv.volume + delta))
        except Exception:
            pass

    def close(self, on_done=None):
        """Tear down the mpv instance without blocking the Tk mainloop.

        mpv.terminate() joins mpv's internal thread, which (when embedded via
        wid on Windows) synchronously posts a message to the embedded HWND
        and waits for it to be processed. If we call terminate() directly on
        the Tk main thread, Tk stops pumping messages while blocked inside
        that call, and the two threads deadlock. Running terminate() on a
        background thread lets Tk's mainloop keep pumping messages so the
        shutdown can actually complete.
        """
        self._cancel_overlay_fade()
        self.deactivate()
        if self._mpv is None:
            self._cancel_resume_tracking()
            if on_done:
                on_done()
            return

        if self._resume_key:
            try:
                pos = self._mpv.time_pos
                if pos and pos > self.RESUME_MIN_SECONDS:
                    self.master.config.set("resume_positions", self._resume_key, pos)
            except Exception:
                pass
        self._cancel_resume_tracking()

        instance = self._mpv
        self._mpv = None
        done = threading.Event()

        def _terminate():
            try:
                instance.terminate()
            except Exception:
                pass
            done.set()

        threading.Thread(target=_terminate, daemon=True).start()

        if on_done:
            self._await_close(done, on_done, time.monotonic())

    def _await_close(self, done, on_done, started_at):
        if done.is_set() or (time.monotonic() - started_at) > 3.0:
            on_done()
            return
        self.after(50, lambda: self._await_close(done, on_done, started_at))
