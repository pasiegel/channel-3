import os

from app import dialogs
from app.ui import RetroListScreen

VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".m4v", ".webm", ".wmv", ".flv", ".mpg", ".mpeg", ".vob"}
AUDIO_EXTS = {".mp3", ".flac", ".wav", ".m4a", ".ogg"}
PLAYLIST_EXTS = {".m3u", ".m3u8"}
PLAYABLE_EXTS = VIDEO_EXTS | AUDIO_EXTS | PLAYLIST_EXTS

RESUME_MIN_SECONDS = 10  # matches PlayerView.RESUME_MIN_SECONDS -- keep in sync


class LocalFilesScreen(RetroListScreen):
    def __init__(self, app, on_back, on_play):
        super().__init__(app, "LOCAL FILES", on_back=on_back)
        self.on_play = on_play
        self.current_path = None  # None = show configured root folders

    def on_show(self):
        self.refresh()
        super().on_show()

    def refresh(self):
        folders = self.app.config.get("local_files", "folders", default=[])

        if self.current_path is None:
            self.set_subtitle(f"{len(folders)} folder(s) configured  —  edit in Settings")
            if not folders:
                self.set_items([("No folders configured. Go to Settings to add one.", None)])
                return
            items = [(f, self._make_open_folder(f)) for f in folders if os.path.isdir(f)]
            self.set_items(items)
            return

        self.set_subtitle(self.current_path)
        entries = []
        try:
            names = sorted(os.listdir(self.current_path))
        except OSError as e:
            self.set_items([(f"Error reading folder: {e}", None)])
            return

        dirs = [n for n in names if os.path.isdir(os.path.join(self.current_path, n))]
        files = [n for n in names if os.path.splitext(n)[1].lower() in PLAYABLE_EXTS]

        items = [("[ .. up ]", self._go_up)]
        for d in dirs:
            full = os.path.join(self.current_path, d)
            items.append((f"[DIR]  {d}", self._make_open_folder(full)))
        for f in files:
            full = os.path.join(self.current_path, f)
            items.append((f, self._make_play(full, f)))

        if not dirs and not files:
            items.append(("(empty — no playable files here)", None))

        self.set_items(items)

    def _make_open_folder(self, path):
        def _open():
            self.current_path = path
            self.refresh()
        return _open

    def _go_up(self):
        folders = self.app.config.get("local_files", "folders", default=[])
        parent = os.path.dirname(self.current_path.rstrip(os.sep))
        if self.current_path in folders or not parent or parent == self.current_path:
            self.current_path = None
        else:
            self.current_path = parent
        self.refresh()

    def _make_play(self, full_path, label):
        def _play():
            loop = self.app.config.get("local_files", "loop_playback", default=False)
            is_playlist = os.path.splitext(full_path)[1].lower() in PLAYLIST_EXTS

            if is_playlist:
                # A saved mpv time_pos doesn't map to a meaningful spot in a
                # multi-file playlist, so playlists aren't resume-tracked.
                self.on_play(full_path, label, return_to=self, loop=loop)
                return

            mode = self.app.config.get("local_files", "resume_playback", default="ask")
            saved = self.app.config.get("resume_positions", default={}).get(full_path)

            if saved and saved > RESUME_MIN_SECONDS and mode != "off":
                start_position = saved
                if mode == "ask" and not dialogs.ask_resume(self.app, label, saved):
                    start_position = None
                self.on_play(
                    full_path, label, return_to=self,
                    resume_key=full_path, start_position=start_position, loop=loop,
                )
                return

            self.on_play(full_path, label, return_to=self, resume_key=full_path, loop=loop)
        return _play
