import json
import os
import uuid

from app import crypto
from app.paths import BASE_DIR

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

DEFAULTS = {
    "local_files": {
        "folders": [],
        "loop_playback": False,
        "resume_playback": "ask"  # "ask" | "on" | "off"
    },
    "resume_positions": {},  # {absolute file path: last position in seconds}
    "youtube": {
        "feeds": []  # [{"name": "Channel Name", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=..."}]
    },
    "iptv": {
        "source": ""  # a playlist URL (http.../https...) or a local .m3u/.m3u8 file path
    },
    "weather": {
        "city": "",
        "lat": None,
        "lon": None
    },
    "jellyfin": {
        "server_url": "",
        "username": "",
        "password": "",
        "device_id": None
    },
    "player": {
        "fullscreen": False,
        "window_width": 960,
        "window_height": 720,
        "scanlines_ui": False,
        "scanlines_mpv": False,
        "text_scale": 1.0
    }
}


def _merge_defaults(data, defaults):
    for key, value in defaults.items():
        if key not in data:
            data[key] = value
        elif isinstance(value, dict) and isinstance(data[key], dict):
            _merge_defaults(data[key], value)
    return data


class Config:
    def __init__(self, path=CONFIG_PATH):
        self.path = path
        self.data = self._load()
        if self._migrate_plaintext_password():
            self.save()

    def _load(self):
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                except json.JSONDecodeError:
                    data = {}
        else:
            data = {}
        data = _merge_defaults(data, DEFAULTS)
        if not data["jellyfin"].get("device_id"):
            data["jellyfin"]["device_id"] = str(uuid.uuid4())
        return data

    def _migrate_plaintext_password(self):
        """One-time upgrade for configs saved before passwords were
        encrypted at rest. Returns True if it changed anything."""
        password = self.data.get("jellyfin", {}).get("password", "")
        if password and not crypto.is_encrypted(password):
            self.data["jellyfin"]["password"] = crypto.encrypt(password)
            return True
        return False

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def get(self, *keys, default=None):
        node = self.data
        for k in keys:
            if not isinstance(node, dict) or k not in node:
                return default
            node = node[k]
        return node

    def set(self, *keys_and_value):
        *keys, value = keys_and_value
        node = self.data
        for k in keys[:-1]:
            node = node.setdefault(k, {})
        node[keys[-1]] = value
        self.save()


config = Config()
