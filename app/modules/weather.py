import threading
import tkinter as tk

import requests

from app import theme
from app.ui import Screen

WMO_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Dense drizzle",
    56: "Light freezing drizzle", 57: "Freezing drizzle",
    61: "Slight rain", 63: "Rain", 65: "Heavy rain",
    66: "Light freezing rain", 67: "Freezing rain",
    71: "Slight snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Slight rain showers", 81: "Rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm w/ hail", 99: "Thunderstorm w/ heavy hail",
}

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def describe(code):
    return WMO_CODES.get(code, f"Unknown ({code})")


class WeatherScreen(Screen):
    def __init__(self, app, on_back):
        super().__init__(app)
        self.on_back = on_back

        header = tk.Frame(self, bg=theme.BG)
        header.pack(fill="x", padx=24, pady=(20, 4))
        tk.Label(
            header, text="▸ WEATHER", bg=theme.BG, fg=theme.ACCENT,
            font=theme.font(20, "bold"), anchor="w",
        ).pack(side="left")

        self.city_label = tk.Label(
            self, text="", bg=theme.BG, fg=theme.FG_DIM, font=theme.font(11), anchor="w"
        )
        self.city_label.pack(fill="x", padx=26, pady=(0, 10))

        self.body = tk.Frame(self, bg=theme.BG)
        self.body.pack(fill="both", expand=True, padx=26)

        self.current_label = tk.Label(
            self.body, text="", bg=theme.BG, fg=theme.FG, font=theme.font(28, "bold"),
            justify="left", anchor="w",
        )
        self.current_label.pack(fill="x", pady=(10, 20), anchor="w")

        self.forecast_label = tk.Label(
            self.body, text="", bg=theme.BG, fg=theme.FG, font=theme.font(13),
            justify="left", anchor="nw",
        )
        self.forecast_label.pack(fill="both", expand=True, anchor="w")

        self.footer = tk.Label(
            self, text="R REFRESH   ESC BACK", bg=theme.BG, fg=theme.FG_DIM,
            font=theme.font(10), anchor="w",
        )
        self.footer.pack(fill="x", padx=26, pady=(0, 14))

        self.bind_key("<Escape>", lambda e: self.on_back())
        self.bind_key("r", lambda e: self.refresh())
        self.bind_key("R", lambda e: self.refresh())

        self._loading = False

    def on_show(self):
        super().on_show()
        self.refresh()

    def refresh(self):
        if self._loading:
            return
        city = self.app.config.get("weather", "city", default="")
        if not city:
            self.current_label.config(text="NO CITY CONFIGURED.")
            self.forecast_label.config(text="GO TO SETTINGS AND SET A CITY NAME.")
            return
        self._loading = True
        self.current_label.config(text="LOADING...")
        self.forecast_label.config(text="")
        threading.Thread(target=self._fetch, args=(city,), daemon=True).start()

    def _fetch(self, city):
        try:
            lat = self.app.config.get("weather", "lat")
            lon = self.app.config.get("weather", "lon")
            resolved_name = city

            if lat is None or lon is None or self.app.config.get("weather", "_geocoded_for") != city:
                geo = requests.get(GEOCODE_URL, params={"name": city, "count": 1}, timeout=10).json()
                results = geo.get("results") or []
                if not results:
                    self.after(0, lambda: self._show_error(f"City not found: {city}"))
                    return
                r = results[0]
                lat, lon = r["latitude"], r["longitude"]
                resolved_name = f"{r.get('name', city)}, {r.get('admin1', '')} {r.get('country_code', '')}".strip()
                self.app.config.set("weather", "lat", lat)
                self.app.config.set("weather", "lon", lon)
                self.app.config.set("weather", "_geocoded_for", city)

            resp = requests.get(FORECAST_URL, params={
                "latitude": lat, "longitude": lon,
                "current": "temperature_2m,weather_code,relative_humidity_2m,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min",
                "temperature_unit": "fahrenheit",
                "wind_speed_unit": "mph",
                "timezone": "auto",
                "forecast_days": 5,
            }, timeout=10).json()

            self.after(0, lambda: self._show_result(resolved_name, resp))
        except requests.RequestException as e:
            # `except ... as e` unbinds `e` when this block exits, but the
            # lambda passed to self.after() doesn't run until later on the
            # Tk event loop -- capture the message as a plain string now,
            # not `e` itself, or the deferred lambda raises NameError.
            message = f"Network error: {e}"
            self.after(0, lambda: self._show_error(message))
        finally:
            self._loading = False

    def _show_error(self, message):
        self.current_label.config(text="ERROR", fg=theme.ERROR)
        self.forecast_label.config(text=message.upper())

    def _show_result(self, city_name, data):
        self.current_label.config(fg=theme.FG)
        self.city_label.config(text=city_name.upper())

        cur = data.get("current", {})
        temp = cur.get("temperature_2m")
        code = cur.get("weather_code")
        humidity = cur.get("relative_humidity_2m")
        wind = cur.get("wind_speed_10m")
        self.current_label.config(
            text=f"{temp:.0f}°F   {describe(code).upper()}\n"
                 f"HUMIDITY {humidity}%   WIND {wind:.0f} MPH"
        )

        daily = data.get("daily", {})
        dates = daily.get("time", [])
        codes = daily.get("weather_code", [])
        highs = daily.get("temperature_2m_max", [])
        lows = daily.get("temperature_2m_min", [])

        lines = []
        for i in range(len(dates)):
            lines.append(f"{dates[i]}   {highs[i]:.0f}/{lows[i]:.0f}°F   {describe(codes[i]).upper()}")
        self.forecast_label.config(text="\n".join(lines))
