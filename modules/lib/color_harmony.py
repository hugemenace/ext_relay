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


from math import tau
from mathutils import Color
from typing import NamedTuple

from ..config import light_rig as light_rig_config


class LightPalette(NamedTuple):
    key: Color
    fill: Color
    rim: Color


# A light's brightness comes from its power, not its colour, so the colour's value is
# always 1. A darker colour would dim the light and work against the power setting.
def hsv_color(hue: float, saturation: float) -> Color:
    color = Color()
    color.hsv = (hue % 1.0, saturation, 1.0)

    return color


def offset_hue(hue: float, degrees: float) -> float:
    return (hue + degrees / light_rig_config.DEGREES_PER_TURN) % 1.0


def hue_from_turn(turn: float) -> float:
    return (turn / tau) % 1.0


def harmony_palette(harmony: str, key_hue: float) -> LightPalette:
    fill_offset, rim_offset = light_rig_config.HARMONY_OFFSETS[harmony]
    key_saturation = light_rig_config.KEY_SATURATION
    fill_saturation = key_saturation * light_rig_config.FILL_SATURATION_FRACTION

    return LightPalette(
        hsv_color(key_hue, key_saturation),
        hsv_color(offset_hue(key_hue, fill_offset), fill_saturation),
        hsv_color(offset_hue(key_hue, rim_offset), light_rig_config.RIM_SATURATION))


# The preview only lowers the power of the other two lights, so all three lights are given the same
# red. Any light from the muted lights that still reaches the model then looks like part of the key.
def key_preview_palette() -> LightPalette:
    preview = hsv_color(
        light_rig_config.KEY_PREVIEW_HUE, light_rig_config.KEY_PREVIEW_SATURATION)

    return LightPalette(preview, preview.copy(), preview.copy())
