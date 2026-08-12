import threading

import feedparser

from app.ui import RetroListScreen


class YouTubeScreen(RetroListScreen):
    def __init__(self, app, on_back, on_play):
        super().__init__(app, "YOUTUBE", on_back=on_back)
        self.on_play = on_play
        self.current_feed = None  # None = show feed list
        self._loading = False

    def on_show(self):
        self.refresh()
        super().on_show()

    def refresh(self):
        feeds = self.app.config.get("youtube", "feeds", default=[])

        if self.current_feed is None:
            self.set_subtitle(f"{len(feeds)} subscription(s)  —  edit in Settings")
            if not feeds:
                self.set_items([("No subscriptions configured. Add channel RSS feeds in Settings.", None)])
                return
            items = [(f["name"], self._make_open_feed(f)) for f in feeds]
            self.set_items(items)
            return

        self.set_subtitle(f"{self.current_feed['name']}  —  loading...")
        self.set_items([("[ .. back to subscriptions ]", self._go_up)])
        if not self._loading:
            self._loading = True
            threading.Thread(target=self._fetch_feed, args=(self.current_feed,), daemon=True).start()

    def _make_open_feed(self, feed):
        def _open():
            self.current_feed = feed
            self.refresh()
        return _open

    def _go_up(self):
        self.current_feed = None
        self.refresh()

    def _fetch_feed(self, feed):
        try:
            parsed = feedparser.parse(feed["url"])
            entries = parsed.entries[:30]
        except Exception as e:
            entries = []
            error = str(e)
        else:
            error = None
        self.after(0, lambda: self._show_entries(feed, entries, error))

    def _show_entries(self, feed, entries, error):
        self._loading = False
        if feed is not self.current_feed:
            return  # user navigated away before fetch finished
        if error:
            self.set_subtitle(f"{feed['name']}  —  error loading feed")
            self.set_items([("[ .. back ]", self._go_up), (f"Error: {error}", None)])
            return
        if not entries:
            self.set_subtitle(f"{feed['name']}  —  no videos found")
            self.set_items([("[ .. back ]", self._go_up)])
            return

        self.set_subtitle(f"{feed['name']}  —  {len(entries)} video(s)")
        items = [("[ .. back to subscriptions ]", self._go_up)]
        for entry in entries:
            title = getattr(entry, "title", "Untitled")
            link = getattr(entry, "link", None)
            if link:
                items.append((title, self._make_play(link, title)))
        self.set_items(items)

    def _make_play(self, url, title):
        def _play():
            self.on_play(url, title, return_to=self)
        return _play
