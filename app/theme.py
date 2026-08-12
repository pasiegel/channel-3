import tkinter.font as tkfont

# Matches the original 240-MP's VCR-OSD look: solid vivid blue background,
# white menu text, a pale-cyan highlight box for the selected item (dark
# text on top of it), and cyan accents for headers / on-screen overlays.
BG = "#1414CC"
FG = "#FFFFFF"
FG_DIM = "#7FB2FF"
ACCENT = "#66E0FF"
ERROR = "#FF5C5C"
SELECT_BG = "#B9EFFF"
SELECT_FG = "#0A0A66"
INPUT_BG = "#0B0BA8"

# "VCR OSD Mono" is the authentic font this project's inspiration uses.
# If the user has it installed (https://www.dafont.com/vcr-osd-mono.font)
# we use it automatically; otherwise fall back to a monospace font -- tried
# in order, since which of these is actually installed varies by platform
# (Consolas: Windows, Menlo: Mac, DejaVu Sans Mono: most Linux distros).
# TkFixedFont always exists (it's one of Tk's own built-in named fonts), so
# it's the final safety net if none of the named fallbacks are present
# either -- resolve_font_family() should never return something Tk can't
# actually render as monospace.
PREFERRED_FONT = "VCR OSD Mono"
FALLBACK_FONTS = ["Consolas", "Menlo", "DejaVu Sans Mono", "Courier New"]
SAFE_FALLBACK_FONT = "TkFixedFont"


def resolve_font_family():
    try:
        families = set(tkfont.families())
    except Exception:
        families = set()
    if PREFERRED_FONT in families:
        return PREFERRED_FONT
    for candidate in FALLBACK_FONTS:
        if candidate in families:
            return candidate
    return SAFE_FALLBACK_FONT


FONT_FAMILY = None  # resolved lazily after a Tk root exists

# User-facing text-size options for Settings -> Player -> Text Size, and
# the multiplier each one applies to every theme.font(...) call across the
# whole app. TEXT_SCALE must be set (from config) before any screen is
# built -- screens are constructed once and cached for the app's lifetime
# (see App._get_screen), so this can't be changed live; a restart is
# needed to see a new size take effect, same as any setting here would be
# if applied mid-session against already-built widgets.
TEXT_SCALE_OPTIONS = [("SMALL", 0.85), ("MEDIUM", 1.0), ("LARGE", 1.2), ("EXTRA LARGE", 1.4)]
TEXT_SCALE = 1.0

# A point-size font renders at the same pixel size regardless of window
# size -- fullscreen just means that same pixel size occupies a much
# smaller fraction of a much bigger display, so text that looked fine
# windowed can look tiny "10 feet away on a TV" in fullscreen. Windowed
# mode was designed around WINDOWED_BASELINE_WIDTH (matches the app's
# default window_width); when fullscreen is on, compute_text_scale()
# additionally scales text up in proportion to how much wider the actual
# screen is than that baseline, so text stays roughly as readable
# relative to the display regardless of its resolution. Clamped on both
# ends: never shrinks text on a small screen, and capped well short of
# the point where rows would start overflowing/clipping (see settings_ui.py
# row layout, which has no overflow protection of its own).
WINDOWED_BASELINE_WIDTH = 960
FULLSCREEN_SCALE_CAP = 3.0
COMBINED_SCALE_MIN = 0.5
COMBINED_SCALE_MAX = 3.5


def compute_text_scale(preset_scale, fullscreen, screen_width):
    """preset_scale: the user's manual Text Size choice (theme.TEXT_SCALE_OPTIONS
    value). fullscreen/screen_width: current fullscreen setting and
    Tk's winfo_screenwidth() -- pass fullscreen=False to skip the
    screen-relative component entirely (windowed behaves exactly as
    before, unaffected by monitor resolution)."""
    if fullscreen and screen_width:
        relative_scale = max(1.0, min(FULLSCREEN_SCALE_CAP, screen_width / WINDOWED_BASELINE_WIDTH))
    else:
        relative_scale = 1.0
    return max(COMBINED_SCALE_MIN, min(COMBINED_SCALE_MAX, preset_scale * relative_scale))


def font(size=14, weight="normal"):
    global FONT_FAMILY
    if FONT_FAMILY is None:
        FONT_FAMILY = resolve_font_family()
    return (FONT_FAMILY, max(1, round(size * TEXT_SCALE)), weight)


def lerp_color(start_hex, end_hex, t):
    """Blend two "#rrggbb" colors; t=0 -> start_hex, t=1 -> end_hex."""
    start_hex = start_hex.lstrip("#")
    end_hex = end_hex.lstrip("#")
    r1, g1, b1 = int(start_hex[0:2], 16), int(start_hex[2:4], 16), int(start_hex[4:6], 16)
    r2, g2, b2 = int(end_hex[0:2], 16), int(end_hex[2:4], 16), int(end_hex[4:6], 16)
    r = round(r1 + (r2 - r1) * t)
    g = round(g1 + (g2 - g1) * t)
    b = round(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"
