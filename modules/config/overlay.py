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


from typing import Literal, NamedTuple


NumberSubtype = Literal["NONE", "FACTOR"]


class OverlaySetting(NamedTuple):
    attribute: str
    label: str
    description: str
    default: float
    minimum: float
    maximum: float
    subtype: NumberSubtype


SCALE = OverlaySetting(
    "overlay_scale", "Draw Size",
    "How large the overlay is drawn, on top of the display scaling Blender already applies",
    1.0, 0.5, 3.0, "NONE")

BACKGROUND_OPACITY = OverlaySetting(
    "overlay_background_opacity", "Background Opacity",
    "How opaque the panel behind the overlay text is, with zero leaving it hidden",
    0.0, 0.0, 1.0, "FACTOR")

SETTINGS = (SCALE, BACKGROUND_OPACITY)

FONT_ID = 0
LEFT_OFFSET = 120

BACKGROUND_PADDING_TOP = 40
BACKGROUND_PADDING_RIGHT = 38
BACKGROUND_PADDING_BOTTOM = 32
BACKGROUND_LEFT_INSET = 72
BACKGROUND_CORNER_RADIUS = 12

STATUS_GAP = 2
STATUS_SEPARATOR = "  •  "
STATUS_LABEL_CREATE = "CREATE"
STATUS_LABEL_RECALL = "RECALL"
STATUS_LABEL_NAVIGATING = "NAVIGATING"

HEADING_GAP = 22
HEADING_STAGES_GAP = 12

STAGES_GAP = 20
STAGES_SEPARATOR = "   →   "
STAGE_FORMAT = "{number}. {label}"

PROPERTY_GAP = 6
PROPERTY_HINT_GAP = 14
PROPERTY_HINT_SHORTCUT_SEPARATOR = "  ·  "

WARNINGS_TOP_GAP = 10
WARNINGS_LABEL_GAP = 6
WARNINGS_LIST_GAP = 14
WARNINGS_SEPARATOR = ", "
WARNINGS_LABEL = "Warnings: None"
WARNINGS_LABEL_FORMAT = "Warnings: {count}"
WARNINGS_EMPTY = "All mesh audits pass."

# Chevrons and dots are sized to line up with the property beside them, which depends on the
# glyph and not on the text size, so they have their own sizes instead of the shared ones.
CHEVRON_FONT_SIZE = 24
CHEVRON_GAP = 12
CHEVRON_X_OFFSET = -2
CHEVRON_Y_OFFSET = -12
CHEVRON_COARSE = "»"
CHEVRON_FINE = "›"

DOT_FONT_SIZE = 13
DOT_GAP = 14
DOT_X_OFFSET = 0
DOT_Y_OFFSET = -9
DOT_COARSE = "●"
DOT_FINE = "○"
