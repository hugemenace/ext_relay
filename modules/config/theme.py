#
#     ▗ ▐▖  ▂▏  ▃▅ ▄▇▛▀▔
#    ▕█▁█▏▟▘▓▌▗▓▀▁ █▙▅▏
#    ▟█▜▓▕█▕█▘▓▘▝▒▏█▒▃▄▖ ▂           ▁  ▂▂▃▅▆▇▛
#    ▟▌▟▌▕█▓▀ ▜▅▆▛ ▀▀▔▔ ▟▓▏  ▅▅   ▄▇█▓▀▐██▛▀▀▔
#    ▔▏▓▘▕▃   ▁▂▂▄▄ ▃  ▗█▛  ▟█▓ ▕██▀▔  ▓█▂▃▖
#   ▗▆▖  ▓█▏▗▇█▒▛▀▔▐█▙ ▟▓▏ ▟█▜█▂▟█▏    ██▀▀▔
#   ███▏▟██▏▟█▒▂▂  ▓██▌█▛▗▆███▒▛▜█▄▂▂▃▃█▙▄▄▄▄▏
#  ▗██▒▓███▏██▓▛▘ ▕█████▌▐█▀▔▐█▙ ▀▜▓▛▀▔▀▀▀▀▔▔
#  ▟█▘██▛▓█▏█▙▂▂▃▃▕██░██▏▝▘  ▕██
#  █▌ ▝▘ ██▏▜▛▛▀▀▔ ▔▔ ▐█▏
#  ▝▏    ▜█▖
#        ▝█▏
#
# Relay: Non-destructive hard-surface and game asset modeling toolkit
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from typing import NamedTuple


class ThemeColor(NamedTuple):
    attribute: str
    label: str
    description: str
    default: tuple[float, float, float]


NEUTRAL = ThemeColor(
    "theme_neutral", "Neutral", "Headings, labels and anything without a role of its own", (1.0, 1.0, 1.0)
)
BACKDROP = ThemeColor("theme_backdrop", "Backdrop", "The panel drawn behind the overlay text", (0.0, 0.0, 0.0))
ACCENT = ThemeColor("theme_accent", "Accent", "Indicators, picked elements and the status line", (0.945, 0.651, 0.447))
ALERT = ThemeColor("theme_alert", "Alert", "Warnings and a typed value that cannot be read", (0.976, 0.616, 0.584))
LIVE = ThemeColor("theme_live", "Live", "A property the mouse is adjusting right now", (0.545, 0.804, 0.553))
INPUT = ThemeColor("theme_input", "Input", "A value being typed in", (0.502, 0.749, 1.0))
STATIC = ThemeColor("theme_static", "Static", "Values that are read back rather than adjusted", (0.855, 0.635, 0.902))

COLORS = (NEUTRAL, BACKDROP, ACCENT, ALERT, LIVE, INPUT, STATIC)

ALPHA_FULL = 1.0
ALPHA_STRONG = 0.9
ALPHA_MEDIUM = 0.65
ALPHA_SOFT = 0.5
ALPHA_HINT = 0.35
ALPHA_DIM = 0.25
ALPHA_FILL = 0.15
ALPHA_NONE = 0.0

LINE_WIDTH_FINE = 1.0
LINE_WIDTH_THIN = 1.5
LINE_WIDTH_REGULAR = 2.0
LINE_WIDTH_BOLD = 3.0

DOT_SIZE_SMALL = 6.0
DOT_SIZE_MEDIUM = 8.0
DOT_SIZE_LARGE = 10.0

FONT_SIZE_SMALL = 12
FONT_SIZE_REGULAR = 16
FONT_SIZE_LARGE = 32
