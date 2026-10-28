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


import bpy

from bpy.types import Context

from ... import HOST
from ...common.bootstrap import versioned_title
from .shared import SEPARATOR, Submenu, by_mode, draw_items, in_select_mode


ITEMS = by_mode(
    object_mode=(
        Submenu("RELAY_MT_primitive", "Primitive", "MESH_CUBE"),
        Submenu("RELAY_MT_sketch", "Sketch", "OUTLINER_DATA_GREASEPENCIL"),
        SEPARATOR,
        Submenu("RELAY_MT_boolean", "Boolean", "MOD_BOOLEAN"),
        Submenu("RELAY_MT_bevel", "Bevel", "MOD_BEVEL"),
        Submenu("RELAY_MT_extrude", "Extrude", "MOD_SOLIDIFY"),
        Submenu("RELAY_MT_replicate", "Replicate", "MOD_ARRAY"),
        Submenu("RELAY_MT_deform", "Deform", "MOD_SIMPLEDEFORM"),
        Submenu("RELAY_MT_simplify", "Simplify", "MOD_REMESH"),
        Submenu("RELAY_MT_shade", "Shade", "MOD_SMOOTH"),
        SEPARATOR,
        Submenu("RELAY_MT_peripheral", "Peripheral", "EXTERNAL_DRIVE"),
        Submenu("RELAY_MT_scene", "Scene", "SCENE_DATA"),
    ),
    edit_mesh=(
        in_select_mode("verts", "set_vertex_distance"),
        in_select_mode("edges", "set_edge_length"),
        in_select_mode("edges", "mark_sharp_and_seam"),
        in_select_mode("faces", "set_quad_size"),
        "set_origin",
        in_select_mode("faces", Submenu("RELAY_MT_id_material", "Assign ID Material", "MATERIAL")),
        SEPARATOR,
        in_select_mode("verts", "create_vertex_group"),
        "create_mesh_attribute",
    ),
)


class RELAY_MT_main(bpy.types.Menu):
    bl_idname = "RELAY_MT_main"
    bl_label = versioned_title(HOST, "Create")

    def draw(self, context: Context) -> None:
        assert self.layout is not None
        draw_items(self.layout, context, ITEMS)


def register() -> None:
    bpy.utils.register_class(RELAY_MT_main)


def unregister() -> None:
    bpy.utils.unregister_class(RELAY_MT_main)
