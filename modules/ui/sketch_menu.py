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

from bpy.types import Context

from ... import HOST
from ...common.ui import menu_title
from .shared import SEPARATOR, draw_items


ITEMS = (
    "sketch_surface_view_align",
    "sketch_surface_set_cursor",
    "view_to_cursor",
    SEPARATOR,
    "draw_shape",
    "geometry_lift",
    "path_smooth",
    "set_origin",
    SEPARATOR,
    "center_align",
    "two_point_align",
    "three_point_align",
)


class RELAY_MT_sketch(bpy.types.Menu):
    bl_idname = "RELAY_MT_sketch"
    bl_label = menu_title(HOST, "Sketch")

    def draw(self, context: Context) -> None:
        assert self.layout is not None
        draw_items(self.layout, context, ITEMS)


def register() -> None:
    bpy.utils.register_class(RELAY_MT_sketch)


def unregister() -> None:
    bpy.utils.unregister_class(RELAY_MT_sketch)
