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

from mathutils import Matrix, Vector
from bpy.types import Context, Event, Mesh

from ...common.shortcuts import Key, describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.viewports import viewport_region_3d
from ...common.objects import create_mesh_object, select_only
from ...common.polling import IN_OBJECT_MODE, IN_VIEW_3D, poll_with_message


PRIMITIVE_SIZE = 2.0

HALF_SIZE = PRIMITIVE_SIZE / 2.0

MeshData = tuple[list[Vector], list[tuple[int, int]], list[tuple[int, ...]]]


def primitive_description(noun: str, enters_edit_mode: bool = False) -> str:
    then = ", then enter edit mode" if enters_edit_mode else ""

    return describe(
        f"Create a {noun} at the 3D cursor, aligned to its rotation{then}",
        ((Key.ALT, "Align to the view instead of the 3D cursor rotation"),),
    )


class PrimitiveOperator(BaseOperator):
    PRIMITIVE_NAME = ""
    ENTER_EDIT_MODE = False

    align_to_view = False

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_VIEW_3D, *IN_OBJECT_MODE)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self.align_to_view = event.alt

        return self.execute(context)

    # The object takes the 3D cursor's rotation. Holding Alt sets `align_to_view`, which points the object's
    # Z axis toward the viewer instead, as Blender's Align to View option does for its own primitives.
    def execute(self, context: Context) -> OperatorResult:
        assert context.scene is not None and context.collection is not None

        cursor = context.scene.cursor
        rotation = cursor.matrix.to_quaternion()

        if self.align_to_view:
            region_3d = viewport_region_3d(context)

            if region_3d is None:
                return {"CANCELLED"}

            rotation = region_3d.view_rotation

        verts, edges, faces = self._primitive_mesh_data()
        matrix = Matrix.LocRotScale((cursor.location)[:], rotation, (1.0, 1.0, 1.0))
        obj = create_mesh_object(self.PRIMITIVE_NAME, matrix, verts, edges, faces, context.collection)

        select_only(context, [obj])

        if self.ENTER_EDIT_MODE:
            assert isinstance(obj.data, Mesh)

            # The vertices are selected before edit mode is entered. Otherwise, `from_pydata`
            # leaves them deselected, and the new geometry cannot be extruded straight away.
            obj.data.vertices.foreach_set("select", [True] * len(obj.data.vertices))
            bpy.ops.object.mode_set(mode="EDIT")

        return {"FINISHED"}

    def _primitive_mesh_data(self) -> MeshData:
        return [], [], []
