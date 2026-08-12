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


def font(size=14, weight="normal"):
    global FONT_FAMILY
    if FONT_FAMILY is None:
        FONT_FAMILY = resolve_font_family()
    return (FONT_FAMILY, size, weight)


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
