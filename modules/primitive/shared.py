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


from bpy.types import Context, Event
from mathutils import Matrix, Vector

from ..lib.operators import Key, describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.viewports import viewport_region_3d
from ...common.objects import create_mesh_object, select_only
from ...common.polling import IN_OBJECT_MODE, IN_VIEW_3D, poll_with_message


PRIMITIVE_SIZE = 2.0

HALF_SIZE = PRIMITIVE_SIZE / 2.0

MeshData = tuple[list[Vector], list[tuple[int, int]], list[tuple[int, ...]]]


def primitive_description(noun: str) -> str:
    return describe(
        f"Create a {noun} at the 3D cursor, aligned to the view",
        ((Key.ALT, "Align to the 3D cursor rotation instead of the view"),),
    )


class PrimitiveOperator(BaseOperator):
    PRIMITIVE_NAME = ""

    align_to_cursor = False

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_VIEW_3D, *IN_OBJECT_MODE)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self.align_to_cursor = event.alt

        return self.execute(context)

    # The view rotation points the object's Z axis toward the viewer, as Blender's Align to View option does
    # for its own primitives. Holding Alt sets `align_to_cursor`, which uses the 3D cursor's rotation instead.
    def execute(self, context: Context) -> OperatorResult:
        assert context.scene is not None and context.collection is not None

        cursor = context.scene.cursor
        rotation = cursor.matrix.to_quaternion()

        if not self.align_to_cursor:
            region_3d = viewport_region_3d(context)

            if region_3d is None:
                return {"CANCELLED"}

            rotation = region_3d.view_rotation

        verts, edges, faces = self._primitive_mesh_data()
        matrix = Matrix.LocRotScale((cursor.location)[:], rotation, (1.0, 1.0, 1.0))
        obj = create_mesh_object(self.PRIMITIVE_NAME, matrix, verts, edges, faces, context.collection)

        select_only(context, [obj])

        return {"FINISHED"}

    def _primitive_mesh_data(self) -> MeshData:
        return [], [], []
