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
from mathutils import Vector
from bpy.types import Context, Event, Object

from ..config import theme as theme_config
from ...common import elements as elements_lib
from ..lib.highlights import draw_element_highlight
from .base_modal_operator_protocol import MixinBase
from ...common.picking import build_pick_mesh, free_pick_mesh, pick_element, unwrap_grab_coord


class PickingMixin(MixinBase):
    def _init_picking(self, context: Context, obj: Object) -> None:
        self._init_picking_without_object()
        self.pick_object = obj
        self.pick_mesh = build_pick_mesh(context, obj)

    # An operator with no object to pick from calls this instead of `_init_picking`.
    def _init_picking_without_object(self) -> None:
        self.pick_mesh = None
        self.element_centers = {}
        self.element_radii = {}
        self.hover = None

    def _pick_coord(self, event: Event) -> tuple[float, float]:
        return unwrap_grab_coord(self.navigation_region, (event.mouse_region_x, event.mouse_region_y))

    def _pick_at(self, event: Event) -> tuple[str, Any] | None:
        if self.pick_mesh is None:
            return None

        return pick_element(
            self.pick_mesh,
            self.pick_object,
            self.navigation_region,
            self.navigation_region_3d,
            self._pick_coord(event),
            self.draw_scale,
        )

    def _update_hover(self, event: Event) -> bool:
        self.hover = self._pick_at(event)

        return True

    # A face centre comes from a search, and the overlay asks for it on every redraw. The picked
    # object cannot move while the operator runs, so each result is cached until teardown.
    def element_center(self, kind: str, element: Any) -> Vector:
        key = (kind, element)

        if key not in self.element_centers:
            self.element_centers[key] = elements_lib.element_center(self.pick_object, kind, element)

        return self.element_centers[key]

    def element_radius(self, kind: str, element: Any) -> float:
        key = (kind, element)

        if key not in self.element_radii:
            self.element_radii[key] = elements_lib.element_radius(self.pick_object, kind, element)

        return self.element_radii[key]

    def _draw_hover_highlight(self) -> None:
        hover = self.hover

        if hover is None or self.navigation_active:
            return

        kind, element = hover

        draw_element_highlight(
            self.pick_object, kind, element, theme_config.ALPHA_SOFT, self.draw_scale, self.navigation_region
        )

    # Finish, cancel and abort can all call this, sometimes before the pick mesh exists.
    # The attribute is cleared before the mesh is freed, so a second call does nothing.
    def _teardown_picking(self) -> None:
        pick_mesh = getattr(self, "pick_mesh", None)

        if pick_mesh is not None:
            self.pick_mesh = None
            self.element_centers.clear()
            self.element_radii.clear()
            free_pick_mesh(pick_mesh)
