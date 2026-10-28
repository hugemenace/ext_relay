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


from typing import Optional
from mathutils import Matrix, Quaternion

from ..lib.operators import describe
from ..core.property_static import Static
from ..core.property_toggle import Toggle
from ...common.elements import element_plane
from ...common.objects import aligned_matrix
from ...common.planes import Plane, plane_rotation
from .shared_align_operator import PickAlignOperator
from ..lib.indicators import draw_indicator_normal, draw_indicator_point
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_center_align(PickAlignOperator):
    bl_idname = "object.relay_center_align"
    bl_label = "Center Align"
    bl_description = describe("Align the selected object to an element on the active object")

    REQUIRED_PICKS = 1
    PICK_PROMPT = "Pick a face, an edge, or a vertex first"

    overlay_properties = {
        "pick": Static("Selection", "Nothing", description="Click a face, an edge, or a vertex"),
        "align_rotation": Toggle("Align Rotation", True, description="Orient the object to the picked element"),
    }

    DEFAULT_ACTIVE_PROPERTY = "align_rotation"

    def _resolve_matrix(self) -> Matrix:
        if not self._has_every_pick():
            return self.original_matrix

        return aligned_matrix(
            self.original_matrix, self._picked_centers()[0], self._resolve_rotation())

    # A picked face can be degenerate, with no usable normal but still a centre.
    # The object is then still moved to the centre, and keeps its own rotation.
    def _resolve_rotation(self) -> Optional[Quaternion]:
        plane = self._picked_plane()

        return plane_rotation(plane) if plane is not None else None

    def _picked_plane(self) -> Optional[Plane]:
        if not self._has_every_pick() or not self._get_property_value("align_rotation"):
            return None

        kind, element = self.picks[0]

        return element_plane(self.pick_object, kind, element)

    def _draw_viewport_content(self) -> None:
        self._draw_pick_highlights()
        self._draw_hover_highlight()
        self._draw_target()

    def _draw_target(self) -> None:
        if not self._has_every_pick():
            return

        target = self._picked_centers()[0]
        plane = self._picked_plane()

        draw_indicator_point(target, self.draw_scale)

        if plane is None:
            return

        draw_indicator_normal(
            target, plane.normal, self._indicator_radius(), self.draw_scale, self.navigation_region)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_center_align)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_center_align)
