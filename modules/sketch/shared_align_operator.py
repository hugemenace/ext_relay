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
from mathutils import Matrix, Vector
from bpy.types import Context, Event, Object

from ..lib.indicators import indicator_radius
from ..config import picking as picking_config
from ...common.operators import OperatorResult
from ..lib.highlights import draw_element_highlight
from ..core.base_modal_operator import BaseModalOperator
from ...common.polling import ACTIVE_AND_TARGET_MESH, ctx_active_object, ctx_other_selected_object, poll_with_message


class PickAlignOperator(BaseModalOperator):
    CURSOR_PICKING = True
    VIEWPORT_DRAWING = True

    REQUIRED_PICKS = 1
    PICK_PROMPT = ""

    aligned_object: Object
    original_matrix: Matrix
    picks: list[tuple[str, Any]]

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *ACTIVE_AND_TARGET_MESH)

    def _on_invoke(self, context: Context) -> None:
        self.aligned_object = ctx_other_selected_object(context)
        self.original_matrix = self.aligned_object.matrix_world.copy()
        self.picks = []

        self._init_picking(context, ctx_active_object(context))

    # Clicking an element that is already picked removes it, so a wrong click is undone with one
    # more click. Past the limit, the oldest pick is dropped, so new picks always replace old ones.
    def _on_pick(self, context: Context, event: Event) -> None:
        hit = self._pick_at(event)

        if hit is None:
            return

        existing = next((pick for pick in self.picks if pick[1] == hit[1]), None)

        if existing is not None:
            self.picks.remove(existing)
        else:
            self.picks.append(hit)
            self.picks = self.picks[-self.REQUIRED_PICKS:]

        self._update_pick_property()

    def _on_undo(self, context: Context) -> None:
        if self.picks:
            self.picks.pop()

        self._update_pick_property()

    def _update_pick_property(self) -> None:
        label = picking_config.PICK_SEPARATOR.join(
            picking_config.ELEMENT_LABELS[kind] for kind, _element in self.picks)

        self.set_resolved_value("pick", label or picking_config.NOTHING_PICKED_LABEL)

    def _on_mouse_move(self, context: Context, event: Event) -> bool:
        return self._update_hover(event)

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        self.aligned_object.matrix_world = self._resolve_matrix()

    def _resolve_matrix(self) -> Matrix:
        raise NotImplementedError

    def _picked_centers(self) -> list[Vector]:
        return [self.element_center(kind, element) for kind, element in self.picks]

    def _has_every_pick(self) -> bool:
        return len(self.picks) >= self.REQUIRED_PICKS

    def _view_direction(self) -> Vector:
        return self.navigation_region_3d.view_rotation @ Vector((0.0, 0.0, 1.0))

    def _indicator_radius(self) -> float:
        picked = (self.element_radius(kind, element) for kind, element in self.picks)

        return indicator_radius(self.navigation_region_3d, max(picked, default=0.0))

    def _finish(self, context: Context) -> OperatorResult:
        if not self._has_every_pick():
            self.report({"WARNING"}, self.PICK_PROMPT)

            return {"RUNNING_MODAL"}

        return super()._finish(context)

    def _on_cancel(self, context: Context) -> None:
        self.aligned_object.matrix_world = self.original_matrix

    def _draw_pick_highlights(self) -> None:
        for kind, element in self.picks:
            draw_element_highlight(
                self.pick_object, kind, element, 1.0, self.draw_scale, self.navigation_region)
