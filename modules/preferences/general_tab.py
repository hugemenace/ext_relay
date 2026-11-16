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
# Relay: A modifier & data-first modeling toolkit
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from bpy.types import UILayout, AddonPreferences

from ... import HOST
from .. import native
from ...common import ui
from ..config import modal as modal_config
from ..config import theme as theme_config
from ..config import overlay as overlay_config
from ..config import predictions as prediction_config


OVERLAY_LABEL = "Overlay"
OVERLAY_ICON = "NODE"

INPUT_LABEL = "Input"
INPUT_ICON = "MOUSE_LMB_DRAG"

THEME_LABEL = "Theme"
THEME_ICON = "COLOR"

PREDICTIONS_LABEL = "Predictions"
PREDICTIONS_ICON = "SHADERFX"

LABEL_SPLIT = 0.4

NATIVE_UNAVAILABLE = "predictions are disabled"


def draw_overlay(layout: UILayout, preferences: AddonPreferences) -> None:
    layout.label(text=OVERLAY_LABEL, icon=OVERLAY_ICON)

    rows = layout.box().column()

    for setting in overlay_config.SETTINGS:
        row = rows.split(factor=LABEL_SPLIT)
        row.label(text=setting.label)
        row.prop(preferences, setting.attribute, text="")

    layout.separator()


def draw_input(layout: UILayout, preferences: AddonPreferences) -> None:
    layout.label(text=INPUT_LABEL, icon=INPUT_ICON)

    rows = layout.box().column()

    for setting in modal_config.SETTINGS:
        row = rows.split(factor=LABEL_SPLIT)
        row.label(text=setting.label)
        row.prop(preferences, setting.attribute, text="")

    layout.separator()


def draw_theme(layout: UILayout, preferences: AddonPreferences) -> None:
    layout.label(text=THEME_LABEL, icon=THEME_ICON)

    rows = layout.box().column()

    for color in theme_config.COLORS:
        row = rows.split(factor=LABEL_SPLIT)
        row.label(text=color.label)
        row.prop(preferences, color.attribute, text="")

    layout.separator()


# The time limit only applies while automatic skipping is on, so its row is greyed out otherwise.
def draw_predictions(layout: UILayout, preferences: AddonPreferences) -> None:
    layout.label(text=PREDICTIONS_LABEL, icon=PREDICTIONS_ICON)

    rows = layout.box().column()

    for setting in (prediction_config.ENABLED, prediction_config.AUTOMATIC_SKIPPING, prediction_config.MAX_TIME):
        row = rows.split(factor=LABEL_SPLIT)
        row.enabled = setting is not prediction_config.MAX_TIME or bool(
            getattr(preferences, prediction_config.AUTOMATIC_SKIPPING.attribute),
        )
        row.label(text=setting.label)
        row.prop(preferences, setting.attribute, text="")

    layout.separator()


def draw_general(layout: UILayout, preferences: AddonPreferences) -> None:
    ui.draw_native_state(layout, HOST, native, NATIVE_UNAVAILABLE)
    draw_predictions(layout, preferences)
    draw_overlay(layout, preferences)
    draw_input(layout, preferences)
    draw_theme(layout, preferences)
