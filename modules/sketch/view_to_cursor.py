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

from bpy.types import Context, SpaceView3D

from ...common.shortcuts import describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import IN_VIEW_3D, poll_with_message
from ...common.planes import plane_from_matrix, plane_rotation


class VIEW3D_OT_relay_view_to_cursor(BaseOperator):
    bl_idname = "view3d.relay_view_to_cursor"
    bl_label = "View to 3D Cursor"
    bl_description = describe("Face the view at the 3D cursor and switch to orthographic")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_VIEW_3D)

    # The 3D cursor's rotation can include a roll that would tilt the view, so the
    # cursor is read as a plane and the plane's upright rotation is used instead.
    def execute(self, context: Context) -> OperatorResult:
        space_data = context.space_data
        assert isinstance(space_data, SpaceView3D)

        region_3d = space_data.region_3d
        assert region_3d is not None

        assert context.scene is not None

        plane = plane_from_matrix(context.scene.cursor.matrix)

        region_3d.view_rotation = plane_rotation(plane)
        region_3d.view_location = plane.origin
        region_3d.view_perspective = "ORTHO"

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(VIEW3D_OT_relay_view_to_cursor)


def unregister() -> None:
    bpy.utils.unregister_class(VIEW3D_OT_relay_view_to_cursor)
