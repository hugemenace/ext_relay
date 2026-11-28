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


from typing import Any
from bpy.types import Object, Region
from bmesh.types import BMEdge, BMFace, BMVert

from ..config import theme as theme_config
from ..preferences.theme import theme_color
from ...common.drawing import draw_lines, draw_points, draw_polygon_fill


# A filled face needs a much lower alpha than a line or a dot to look as strong, so each kind has
# its own alpha here. A caller only scales that alpha, which is how a hover dims a whole highlight.
def draw_element_highlight(
    obj: Object,
    kind: str,
    element: Any,
    alpha_scale: float,
    scale: float,
    region: Region,
) -> None:
    if kind == "FACE":
        draw_face_fill(obj, element, theme_config.ALPHA_DIM * alpha_scale)

        return

    color = (*theme_color(theme_config.ACCENT), theme_config.ALPHA_FULL * alpha_scale)

    if kind == "EDGE":
        draw_edge_line(obj, element, color, scale, region)

        return

    draw_vertex_point(obj, element, color, scale)


def draw_face_fill(obj: Object, face: BMFace, alpha: float) -> None:
    coords = [obj.matrix_world @ vert.co for vert in face.verts]

    draw_polygon_fill(coords, (*theme_color(theme_config.ACCENT), alpha))


def draw_edge_line(obj: Object, edge: BMEdge, color: tuple[float, ...], scale: float, region: Region) -> None:
    coords = [(obj.matrix_world @ vert.co)[:] for vert in edge.verts]

    draw_lines(coords, color, theme_config.LINE_WIDTH_BOLD * scale, region)


def draw_vertex_point(obj: Object, vert: BMVert, color: tuple[float, ...], scale: float) -> None:
    draw_points([(obj.matrix_world @ vert.co)[:]], color, theme_config.DOT_SIZE_LARGE * scale)
