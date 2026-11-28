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


from bpy.types import UILayout, AddonPreferences

from ... import HOST
from .. import native
from ...common import ui
from ...common import predict_preferences
from ..config import modal as modal_config
from ..config import theme as theme_config
from ..config import overlay as overlay_config


OVERLAY_LABEL = "Overlay"
OVERLAY_ICON = "NODE"

INPUT_LABEL = "Input"
INPUT_ICON = "MOUSE_LMB_DRAG"

THEME_LABEL = "Theme"
THEME_ICON = "COLOR"

PREDICTIONS_LABEL = "Predictions"
PREDICTIONS_ICON = "SHADERFX"

NATIVE_UNAVAILABLE = "predictions are disabled"

PREDICTIONS = (predict_preferences.ENABLED, predict_preferences.AUTOMATIC_SKIPPING, predict_preferences.MAX_TIME)


# The time limit only applies while automatic skipping is on, so its row is greyed out otherwise.
def draw_general(layout: UILayout, preferences: AddonPreferences) -> None:
    automatic = bool(getattr(preferences, predict_preferences.AUTOMATIC_SKIPPING.attribute))

    ui.draw_native_state(layout, HOST, native, NATIVE_UNAVAILABLE)
    ui.draw_settings(
        layout, preferences, PREDICTIONS_LABEL, PREDICTIONS_ICON, PREDICTIONS,
        () if automatic else (predict_preferences.MAX_TIME,),
    )
    ui.draw_settings(layout, preferences, OVERLAY_LABEL, OVERLAY_ICON, overlay_config.SETTINGS)
    ui.draw_settings(layout, preferences, INPUT_LABEL, INPUT_ICON, modal_config.SETTINGS)
    ui.draw_settings(layout, preferences, THEME_LABEL, THEME_ICON, theme_config.COLORS)
