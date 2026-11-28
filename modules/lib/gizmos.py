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


import bpy

from bpy.types import Region
from collections.abc import Sequence
from mathutils import Color, Matrix, Vector

from ..config import theme as theme_config
from ...common.drawing import draw_gradient_lines, draw_lines, draw_points


# The axis colours come from Blender's theme, so the gizmo matches
# the viewport's axis colours, including in custom themes.
def axis_colors() -> tuple[Color, Color, Color]:
    preferences = bpy.context.preferences
    assert preferences is not None
    interface = preferences.themes[0].user_interface

    return (interface.axis_x, interface.axis_y, interface.axis_z)


def axis_color(axis: int, alpha: float) -> tuple[float, ...]:
    return (*axis_colors()[axis][:], alpha)


# The axis is normalized so that the object's scale does not change the arm's
# length, and all three arms stay the same length with a non-uniform scale.
def axis_direction(matrix: Matrix, axis: int) -> Vector:
    unit = Vector((0.0, 0.0, 0.0))
    unit[axis] = 1.0

    return (matrix.to_3x3() @ unit).normalized()


# An indicator is dimmed unless one of its properties is active, so
# that only the indicator for the property being changed stands out.
def emphasis_alpha(emphasized: bool) -> float:
    return theme_config.ALPHA_FULL if emphasized else theme_config.ALPHA_DIM


# Each extent is a signed length along the axis from the object's origin, so a span in both
# directions has one negative and one positive extent. Each arm fades out away from the origin.
def draw_axis_span(
    matrix: Matrix,
    axis: int,
    extents: Sequence[float],
    color: Sequence[float],
    scale: float,
    region: Region,
) -> None:
    origin = matrix.translation
    direction = axis_direction(matrix, axis)
    faded = (*color[:3], theme_config.ALPHA_NONE)

    for length in extents:
        if not length:
            continue

        draw_gradient_lines(
            [origin[:], (origin + direction * length)[:]], [color, faded],
            theme_config.LINE_WIDTH_REGULAR * scale, region)


def draw_axis_gizmo(matrix: Matrix, radius: float, axis: int, flipped: bool, scale: float, region: Region) -> None:
    origin = matrix.translation
    line_width = theme_config.LINE_WIDTH_REGULAR * scale

    for index, color in enumerate(axis_colors()):
        direction = axis_direction(matrix, index) * radius

        if index != axis:
            draw_lines(
                [(origin - direction)[:], (origin + direction)[:]],
                (*color[:], theme_config.ALPHA_DIM), line_width, region)
            continue

        kept = origin - direction if flipped else origin + direction
        mirrored = origin + direction if flipped else origin - direction

        draw_lines([origin[:], kept[:]], (*color[:], theme_config.ALPHA_FULL), line_width, region)
        draw_gradient_lines(
            [origin[:], mirrored[:]],
            [(*color[:], theme_config.ALPHA_FULL), (*color[:], theme_config.ALPHA_NONE)],
            line_width, region)
        draw_points(
            [kept[:]], (*color[:], theme_config.ALPHA_FULL),
            theme_config.DOT_SIZE_MEDIUM * scale)
