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

from typing import Any
from mathutils import Vector
from bpy.types import Context, Event, Object

from ...common.shortcuts import Key, describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.elements import selected_element_centers
from ...common.objects import data_is_shared, objects_bounds_center, shift_origin
from ...common.meshes import get_object_mesh, offset_edit_mesh_vertices, offset_mesh_vertices
from ...common.polling import (
    EDIT_MESHES, SELECTED_MESHES, ctx_is_edit_mesh_mode, ctx_objects_in_mode, ctx_selected_objects, poll_with_message,
)


class OBJECT_OT_relay_set_origin(BaseOperator):
    bl_idname = "object.relay_set_origin"
    bl_label = "Set Origin"
    bl_description = describe(
        "Set the origin of each selected object to its bounding box center",
        ((Key.ALT, "Set the origin to the 3D cursor instead"),),
    )

    to_cursor = False

    @classmethod
    def poll(cls, context: Context) -> bool:
        if ctx_is_edit_mesh_mode(context):
            return poll_with_message(cls, context, *EDIT_MESHES)

        return poll_with_message(cls, context, *SELECTED_MESHES)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if ctx_is_edit_mesh_mode(context):
            return describe("Set the origin to the center of the selected geometry")

        return cls.bl_description

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self.to_cursor = event.alt

        return self.execute(context)

    def execute(self, context: Context) -> OperatorResult:
        if ctx_is_edit_mesh_mode(context):
            return self._set_selection_origins(context)

        return self._set_object_origins(context)

    def _set_object_origins(self, context: Context) -> OperatorResult:
        assert context.scene is not None

        cursor = context.scene.cursor.location.copy()
        moved: list[Object] = []
        shared: list[Object] = []

        for obj in ctx_selected_objects(context):
            mesh = get_object_mesh(obj)

            if data_is_shared(mesh):
                shared.append(obj)
                continue

            target = cursor if self.to_cursor else objects_bounds_center([obj])
            offset = obj.matrix_world.inverted_safe() @ target

            offset_mesh_vertices(mesh, offset)
            shift_origin(obj, offset)
            moved.append(obj)

        return self._report_origins(moved, shared)

    # The selections of every mesh in edit mode give one shared centre, so every origin
    # is moved to the same point. A mesh with nothing selected keeps its origin.
    def _set_selection_origins(self, context: Context) -> OperatorResult:
        objects = ctx_objects_in_mode(context)
        selections = {obj: selected_element_centers(obj) for obj in objects}
        points = [point for centers in selections.values() for point in centers]

        if not points:
            self.report({"ERROR"}, "Select at least one element")

            return {"CANCELLED"}

        target = sum(points, Vector()) / len(points)
        moved: list[Object] = []
        shared: list[Object] = []

        for obj, centers in selections.items():
            if not centers:
                continue

            if data_is_shared(get_object_mesh(obj)):
                shared.append(obj)
                continue

            offset = obj.matrix_world.inverted_safe() @ target

            offset_edit_mesh_vertices(obj, offset)
            shift_origin(obj, offset)
            moved.append(obj)

        return self._report_origins(moved, shared)

    def _report_origins(self, moved: list[Object], shared: list[Object]) -> OperatorResult:
        if not moved:
            self.report({"ERROR"}, "The selected mesh data is shared with other objects")

            return {"CANCELLED"}

        skipped = f", skipped {len(shared)} sharing mesh data" if shared else ""

        self.report({"INFO"}, f"Set the origin of {len(moved)} object(s){skipped}")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_set_origin)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_set_origin)
