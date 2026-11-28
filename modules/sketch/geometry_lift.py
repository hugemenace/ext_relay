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
from bpy.types import Context, Event

from ...common.shortcuts import describe
from ..core.property_static import Static
from ...common.meshes import lifted_geometry
from ..config import picking as picking_config
from ...common.operators import OperatorResult
from ..lib.highlights import draw_element_highlight
from ...common.objects import create_mesh_object, select_only
from ...common.polling import SINGLE_ACTIVE_MESH, ctx_active_object, poll_with_message
from ..core.base_modal_operator import BaseModalOperator, register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_geometry_lift(BaseModalOperator):
    bl_idname = "object.relay_geometry_lift"
    bl_label = "Geometry Lift"
    bl_description = describe("Copy geometry picked from the active mesh into a new object")

    CURSOR_PICKING = True
    VIEWPORT_DRAWING = True

    overlay_properties = {
        "pick": Static("Selection", "Nothing", description="Select any number of faces, edges, or vertices"),
    }

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_ACTIVE_MESH)

    def _on_invoke(self, context: Context) -> None:
        self.picked_elements: list[tuple[str, Any]] = []

        self._init_picking(context, ctx_active_object(context))

    def _on_pick(self, context: Context, event: Event) -> None:
        hit = self._pick_at(event)

        if hit is None:
            return

        if hit in self.picked_elements:
            self.picked_elements.remove(hit)
        else:
            self.picked_elements.append(hit)

        self._update_pick_property()

    def _on_undo(self, context: Context) -> None:
        if self.picked_elements:
            self.picked_elements.pop()

        self._update_pick_property()

    def _on_mouse_move(self, context: Context, event: Event) -> bool:
        return self._update_hover(event)

    def _update_pick_property(self) -> None:
        self.set_resolved_value("pick", self._pick_label())

    def _pick_label(self) -> str:
        count = len(self.picked_elements)

        if not count:
            return picking_config.NOTHING_PICKED_LABEL

        return f'{count} {"element" if count == 1 else "elements"}'

    def _finish(self, context: Context) -> OperatorResult:
        if not self.picked_elements:
            self.report({"WARNING"}, "Pick at least one face, edge, or vertex first")

            return {"RUNNING_MODAL"}

        return super()._finish(context)

    # The new object uses the source object's matrix, so its origin is in the same place. It also takes the
    # source's name, which Blender suffixes, so the new object is listed next to the source in the outliner.
    def _on_finish(self, context: Context) -> None:
        verts, edges, faces = lifted_geometry(self.picked_elements)
        matrix = self.pick_object.matrix_world.copy()
        assert context.collection is not None
        obj = create_mesh_object(self.pick_object.name, matrix, verts, edges, faces, context.collection)

        select_only(context, [obj])

    def _draw_viewport_content(self) -> None:
        self._draw_pick_highlights()
        self._draw_hover_highlight()

    def _draw_pick_highlights(self) -> None:
        for kind, element in self.picked_elements:
            draw_element_highlight(self.pick_object, kind, element, 1.0, self.draw_scale, self.navigation_region)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_geometry_lift)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_geometry_lift)
