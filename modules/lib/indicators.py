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


from mathutils import Color, Vector
from collections.abc import Sequence
from bpy.types import Region, RegionView3D

from ..config import theme as theme_config
from ..preferences.theme import theme_color
from ..config import drawing as drawing_config
from ...common.planes import Plane, plane_bitangent
from ...common.drawing import draw_gradient_lines, draw_lines, draw_plane_disc, draw_points


# An indicator sized only by its element would become tiny as the view zooms out, so a fraction of
# the view distance sets its minimum size. An indicator with no element size uses that minimum.
def indicator_radius(region_3d: RegionView3D, element_radius: float = 0.0) -> float:
    return max(
        element_radius * drawing_config.PLANE_RADIUS_SCALE,
        region_3d.view_distance * drawing_config.INDICATOR_MIN_VIEW_FRACTION)


def draw_indicator_point(point: Vector, scale: float) -> None:
    color = (*theme_color(theme_config.NEUTRAL), theme_config.ALPHA_STRONG)

    draw_points([(point)[:]], color, theme_config.DOT_SIZE_SMALL * scale)


def draw_indicator_normal(origin: Vector, normal: Vector, radius: float, scale: float, region: Region) -> None:
    color = (*theme_color(theme_config.NEUTRAL), theme_config.ALPHA_STRONG)
    end = origin + normal * (radius * drawing_config.NORMAL_LENGTH_FACTOR)

    draw_lines([(origin)[:], (end)[:]], color, theme_config.LINE_WIDTH_REGULAR * scale, region)


# Each ray fades out away from its origin, so the ray shows a direction instead
# of a distance, and its far end does not draw attention away from the origin.
def draw_direction_rays(
    origin: Vector,
    rays: Sequence[tuple[Vector, Color]],
    length: float,
    scale: float,
    region: Region,
) -> None:
    for direction, color in rays:
        draw_gradient_lines(
            [(origin)[:], (origin + direction * length)[:]],
            [(*color[:], theme_config.ALPHA_STRONG), (*color[:], theme_config.ALPHA_NONE)],
            theme_config.LINE_WIDTH_REGULAR * scale, region)


# A plane is drawn as a disc with its normal at the centre. The disc is drawn in a faint accent
# colour and the normal in a neutral colour, so the direction stands out more than the surface.
def draw_plane_indicator(plane: Plane, radius: float, scale: float, region: Region) -> None:
    accent = theme_color(theme_config.ACCENT)

    fill = (*accent, theme_config.ALPHA_FILL)
    border = (*accent, theme_config.ALPHA_MEDIUM)

    draw_plane_disc(
        plane.origin, plane.tangent, plane_bitangent(plane),
        radius, fill, border, theme_config.LINE_WIDTH_THIN * scale)

    draw_indicator_normal(plane.origin, plane.normal, radius, scale, region)
    draw_indicator_point(plane.origin, scale)
