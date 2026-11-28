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

from mathutils import Vector

from .shared import HALF_SIZE, MeshData, PrimitiveOperator, primitive_description


class OBJECT_OT_relay_create_plane(PrimitiveOperator):
    bl_idname = "object.relay_create_plane"
    bl_label = "Create Plane"
    bl_description = primitive_description("plane")

    PRIMITIVE_NAME = "Plane"

    def _primitive_mesh_data(self) -> MeshData:
        verts = [
            Vector((-HALF_SIZE, -HALF_SIZE, 0.0)),
            Vector((HALF_SIZE, -HALF_SIZE, 0.0)),
            Vector((HALF_SIZE, HALF_SIZE, 0.0)),
            Vector((-HALF_SIZE, HALF_SIZE, 0.0)),
        ]

        return verts, [], [(0, 1, 2, 3)]


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_create_plane)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_create_plane)
