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


FACES = (
    (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
    (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
)


class OBJECT_OT_relay_create_cube(PrimitiveOperator):
    bl_idname = "object.relay_create_cube"
    bl_label = "Create Cube"
    bl_description = primitive_description("cube")

    PRIMITIVE_NAME = "Cube"

    def _primitive_mesh_data(self) -> MeshData:
        verts = [
            Vector((-HALF_SIZE, -HALF_SIZE, -HALF_SIZE)),
            Vector((HALF_SIZE, -HALF_SIZE, -HALF_SIZE)),
            Vector((HALF_SIZE, HALF_SIZE, -HALF_SIZE)),
            Vector((-HALF_SIZE, HALF_SIZE, -HALF_SIZE)),
            Vector((-HALF_SIZE, -HALF_SIZE, HALF_SIZE)),
            Vector((HALF_SIZE, -HALF_SIZE, HALF_SIZE)),
            Vector((HALF_SIZE, HALF_SIZE, HALF_SIZE)),
            Vector((-HALF_SIZE, HALF_SIZE, HALF_SIZE)),
        ]

        return verts, [], list(FACES)


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_create_cube)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_create_cube)
