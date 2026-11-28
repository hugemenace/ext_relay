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
from bpy.types import Context, Event, Object

from ..core.property_static import Static
from ..core.property_numeric import Numeric
from ...common.shortcuts import Key, describe
from ...common.operators import OperatorResult
from ...common.meshes import has_selected_elements
from ...common.polling import SINGLE_EDIT_MESH, poll_with_message
from ..core.base_modal_operator import BaseModalOperator, register_modal_operator, unregister_modal_operator
from ...common.vertex_groups import (
    create_vertex_group, find_vertex_group, read_vertex_group_selected, remove_selected_from_vertex_group,
    remove_vertex_group, restore_vertex_group, snapshot_vertex_group, write_vertex_group_selected,
)


VERTEX_GROUP_NAME = "Relay_VertexGroup"
FULL_WEIGHT = 1.0


class MESH_OT_relay_vertex_group(BaseModalOperator):
    bl_idname = "mesh.relay_vertex_group"
    bl_label = "Vertex Group"
    bl_description = describe("Create a vertex group from the selected vertices")

    SUPPORTS_RECALL = True

    overlay_properties = {
        "name": Static(
            "Name", VERTEX_GROUP_NAME,
            description="Automatically generated vertex group name",
        ),
        "weight": Numeric(
            "Weight", FULL_WEIGHT,
            step=0.1, fine_step=0.05, min=0.0, max=1.0,
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "weight"

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.recall_mode:
            return describe(
                "Recall this vertex group",
                (
                    (Key.CTRL, "Delete this vertex group"),
                    (Key.ALT, "Remove the selected vertices from this vertex group"),
                    (Key.SHIFT, "Override a mixed selection and use the highest weight"),
                ),
            )

        return describe(
            "Interactively create a vertex group for the selected vertices",
            ((Key.ALT, f"Instantly create a vertex group with a weight of {FULL_WEIGHT}"),),
        )

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        obj = context.edit_object
        assert obj is not None

        if self.recall_mode:
            return super().invoke(context, event)

        if not has_selected_elements(obj, "verts"):
            self.report({"WARNING"}, "Select at least one vertex")

            return {"CANCELLED"}

        if event.alt:
            return self._apply_instant(obj)

        return super().invoke(context, event)

    def _apply_instant(self, obj: Object) -> OperatorResult:
        name = create_vertex_group(obj, VERTEX_GROUP_NAME)
        write_vertex_group_selected(obj, name, FULL_WEIGHT)

        self.report({"INFO"}, f'Created vertex group "{name}"')

        return {"FINISHED"}

    def _remove_selected(self, obj: Object) -> OperatorResult:
        removed = remove_selected_from_vertex_group(obj, self.vertex_group_name)

        if not removed:
            self.report({"INFO"}, f"None of the selected vertices belong to: {self.vertex_group_name}")

            return {"CANCELLED"}

        vertices = "vertex" if removed == 1 else "vertices"
        self.report({"INFO"}, f"Removed {removed} {vertices} from: {self.vertex_group_name}")

        return {"FINISHED"}

    def _recall_invoke_guard(self, context: Context, event: Event) -> OperatorResult | None:
        obj = context.edit_object
        assert obj is not None

        if find_vertex_group(obj, self.vertex_group_name) is None:
            self.report({"WARNING"}, "The vertex group to recall could not be found")

            return {"CANCELLED"}

        if event.ctrl:
            remove_vertex_group(obj, self.vertex_group_name)
            self.report({"INFO"}, f"Deleted the vertex group: {self.vertex_group_name}")

            return {"FINISHED"}

        if not has_selected_elements(obj, "verts"):
            self.report({"WARNING"}, "Select at least one vertex")

            return {"CANCELLED"}

        if event.alt:
            return self._remove_selected(obj)

        self.selected_weights = read_vertex_group_selected(obj, self.vertex_group_name)

        if not event.shift and len(set(self.selected_weights)) > 1:
            self.report({"WARNING"}, "The selected vertices have different weights (hold Shift to override)")

            return {"CANCELLED"}

        return None

    def _recall_status_name(self) -> str | None:
        return "Vertex Group"

    def _on_invoke(self, context: Context) -> None:
        self.obj = context.edit_object
        assert self.obj is not None

        if self.recall_mode:
            self._set_property_value("name", self.vertex_group_name)
            self.recall_snapshot = snapshot_vertex_group(self.obj, self.vertex_group_name)

            if self.selected_weights:
                self.set_resolved_value("weight", max(self.selected_weights))

            return

        self.vertex_group_name = create_vertex_group(self.obj, VERTEX_GROUP_NAME)
        self._set_property_value("name", self.vertex_group_name)

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        assert self.obj is not None

        weight = self._get_property_value("weight")
        write_vertex_group_selected(self.obj, self.vertex_group_name, weight)

    def _on_cancel(self, context: Context) -> None:
        assert self.obj is not None

        if self.recall_mode:
            restore_vertex_group(self.obj, self.vertex_group_name, self.recall_snapshot)

            return

        remove_vertex_group(self.obj, self.vertex_group_name)


def register() -> None:
    register_modal_operator(MESH_OT_relay_vertex_group)


def unregister() -> None:
    unregister_modal_operator(MESH_OT_relay_vertex_group)
