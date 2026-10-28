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
from bpy.types import Context
from mathutils import Matrix, Quaternion, Vector

from ..lib.operators import describe
from ..core.property_static import Static
from ..core.property_toggle import Toggle
from ..config import theme as theme_config
from ..core.property_numeric import Numeric
from ..preferences.theme import theme_color
from ...common.elements import element_plane
from ..config import sketch as sketch_config
from ...common.planes import DEGENERATE_EPSILON
from .shared_align_operator import PickAlignOperator
from ...common.drawing import draw_lines, draw_points
from ...common.objects import aligned_matrix, axis_alignment_rotation
from ..lib.indicators import draw_indicator_normal, draw_indicator_point
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_two_point_align(PickAlignOperator):
    bl_idname = "object.relay_two_point_align"
    bl_label = "Two Point Align"
    bl_description = describe("Align the selected object along a line between two picked elements")

    REQUIRED_PICKS = 2
    PICK_PROMPT = "Pick two faces, edges, or vertices first"

    overlay_properties = {
        "pick": Static("Selection", "Nothing", description="Click two faces, edges, or vertices"),
        "factor": Numeric(
            "Factor", 0.5,
            step=0.1, fine_step=0.01, min=0.0, max=1.0,
            visible_when=lambda values: not values["snapping"],
        ),
        "divisions": Numeric(
            "Divisions", 1,
            step=2, fine_step=1, min=0, max=sketch_config.MAXIMUM_DIVISIONS, mouse_stepped=True, integer=True,
            visible_when=lambda values: values["snapping"],
        ),
        "position": Numeric(
            "Position", 1,
            step=1, fine_step=1, min=0, max=sketch_config.MAXIMUM_DIVISIONS + 1, mouse_stepped=True, integer=True,
            visible_when=lambda values: values["snapping"],
        ),
        "snapping": Toggle("Snapping", False, description="Snap to evenly spaced positions"),
        "align_rotation": Toggle("Align Rotation", True, description="Orient the object to the selection"),
    }

    DEFAULT_ACTIVE_PROPERTY = ("factor", "position")

    # The position's maximum is fixed, not tied to the number of divisions, so reducing the divisions can
    # leave the position past the end. It is clamped here so that the overlay shows a position on the line.
    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        if self._get_property_value("snapping"):
            self.set_resolved_value("position", self._snapped_position())

        super()._on_property_change(context, changed)

    def _snap_slots(self) -> int:
        return int(self._get_property_value("divisions")) + 1

    def _snapped_position(self) -> int:
        return min(int(self._get_property_value("position")), self._snap_slots())

    def _resolved_factor(self) -> float:
        if not self._get_property_value("snapping"):
            return self._get_property_value("factor")

        return self._snapped_position() / self._snap_slots()

    def _resolve_matrix(self) -> Matrix:
        span = self._picked_span()

        if span is None:
            return self.original_matrix

        start, end = span

        return aligned_matrix(
            self.original_matrix, start.lerp(end, self._resolved_factor()), self._resolve_rotation())

    def _resolve_rotation(self) -> Optional[Quaternion]:
        normal = self._aligned_normal()

        if normal is None:
            return None

        _, rotation, _ = self.original_matrix.decompose()

        return axis_alignment_rotation(rotation, normal)

    # The two normals are averaged, so two edges on opposite sides of a cube's top face give
    # the same normal as the face. Opposite normals cancel out, and then no normal is used.
    def _aligned_normal(self) -> Optional[Vector]:
        if not self._get_property_value("align_rotation"):
            return None

        summed = Vector()

        for kind, element in self.picks:
            plane = element_plane(self.pick_object, kind, element)

            if plane is None:
                return None

            summed += plane.normal

        if summed.length_squared < DEGENERATE_EPSILON:
            return None

        return summed.normalized()

    def _picked_span(self) -> Optional[tuple[Vector, Vector]]:
        if not self._has_every_pick():
            return None

        first, second = self._picked_centers()

        return (first, second)

    def _draw_viewport_content(self) -> None:
        self._draw_pick_highlights()
        self._draw_hover_highlight()
        self._draw_line()

    def _draw_line(self) -> None:
        span = self._picked_span()

        if span is None:
            return

        start, end = span
        target = start.lerp(end, self._resolved_factor())
        color = (*theme_color(theme_config.ACCENT), theme_config.ALPHA_STRONG)

        draw_lines(
            [(start)[:], (end)[:]], color, theme_config.LINE_WIDTH_REGULAR * self.draw_scale, self.navigation_region
        )
        self._draw_snap_dots(start, end)
        self._draw_normal(target)
        draw_indicator_point(target, self.draw_scale)

    def _draw_normal(self, target: Vector) -> None:
        normal = self._aligned_normal()

        if normal is None:
            return

        draw_indicator_normal(
            target, normal, self._indicator_radius(), self.draw_scale, self.navigation_region)

    def _draw_snap_dots(self, start: Vector, end: Vector) -> None:
        if not self._get_property_value("snapping"):
            return

        slots = self._snap_slots()
        color = (*theme_color(theme_config.NEUTRAL), theme_config.ALPHA_SOFT)
        coords = [(start.lerp(end, slot / slots))[:] for slot in range(slots + 1)]

        draw_points(coords, color, theme_config.DOT_SIZE_SMALL * self.draw_scale)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_two_point_align)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_two_point_align)
