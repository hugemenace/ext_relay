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


from typing import cast
from math import radians
from bpy.types import Context
from mathutils import Matrix, Quaternion, Vector

from ...common.shortcuts import describe
from ..core.property_static import Static
from ..core.property_toggle import Toggle
from ..config import theme as theme_config
from ..core.property_numeric import Numeric
from ..preferences.theme import theme_color
from ...common.objects import aligned_matrix
from ...common.operators import OperatorResult
from ..core.property_options_list import OptionsList
from .shared_align_operator import PickAlignOperator
from ...common.circles import circle_point, circumcenter
from ...common.drawing import draw_circle_outline, draw_lines
from ..lib.indicators import draw_indicator_normal, draw_indicator_point
from ...common.planes import Plane, plane_from_three_points, plane_rotation
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_three_point_align(PickAlignOperator):
    bl_idname = "object.relay_three_point_align"
    bl_label = "Three Point Align"
    bl_description = describe("Align the selected object to a plane through three picked elements")

    REQUIRED_PICKS = 3
    PICK_PROMPT = "Pick three faces, edges, or vertices that are not in a line"

    overlay_properties = {
        "pick": Static("Selection", "Nothing", description="Click three faces, edges, or vertices"),
        "offset": Numeric(
            "Offset", 0.0,
            step=0.1, fine_step=0.01, unit="LENGTH",
            visible_when=lambda values: values["center"] == "CIRCUMCENTER",
        ),
        "angle": Numeric(
            "Angle", 0.0,
            step=radians(15.0), fine_step=radians(1.0), min=radians(-180.0), max=radians(180.0),
            wrap=True, unit="ANGLE",
            visible_when=lambda values: values["center"] == "CIRCUMCENTER",
        ),
        "center": OptionsList(
            "Center", {"Centroid": "CENTROID", "Circumcenter": "CIRCUMCENTER"},
            description="The central point of the selection",
        ),
        "align_rotation": Toggle("Align Rotation", True, description="Orient the object to the selection"),
    }

    DEFAULT_ACTIVE_PROPERTY = ("offset", "center")

    def _picked_points(self) -> tuple[Vector, Vector, Vector] | None:
        if not self._has_every_pick():
            return None

        first, second, third = self._picked_centers()

        return (first, second, third)

    def _picked_plane(self) -> Plane | None:
        points = self._picked_points()

        if points is None:
            return None

        return plane_from_three_points(*points, self._view_direction())

    def _picked_circle(self) -> tuple[Vector, float] | None:
        points = self._picked_points()

        if points is None or self._get_property_value("center") != "CIRCUMCENTER":
            return None

        center = circumcenter(*points)

        if center is None:
            return None

        return (center, (points[0] - center).length)

    # The tangent points at the first pick, so an angle of zero is at that pick. A
    # tangent from `stable_tangent` would point along an arbitrary world axis instead.
    def _circle_tangent(self, plane: Plane, center: Vector) -> Vector:
        points = self._picked_points()
        assert points is not None

        spoke = points[0] - center

        return spoke.normalized() if spoke.length_squared > 0 else plane.tangent

    def _resolve_location(self, plane: Plane) -> Vector:
        circle = self._picked_circle()

        if circle is None:
            return plane.origin

        center, _ = circle
        tangent = self._circle_tangent(plane, center)

        return circle_point(
            center, tangent, plane.normal, self._get_property_value("offset"), self._get_property_value("angle"))

    def _resolve_rotation(self, plane: Plane) -> Quaternion | None:
        if not self._get_property_value("align_rotation"):
            return None

        return plane_rotation(plane)

    def _resolve_matrix(self) -> Matrix:
        plane = self._picked_plane()

        if plane is None:
            return self.original_matrix

        return aligned_matrix(self.original_matrix, self._resolve_location(plane), self._resolve_rotation(plane))

    # Three picks in a line do not define a plane, so this also checks
    # the plane after the base class checks the number of picks.
    def _finish(self, context: Context) -> OperatorResult:
        if self._picked_plane() is None:
            self.report({"WARNING"}, self.PICK_PROMPT)

            return {"RUNNING_MODAL"}

        return super()._finish(context)

    def _draw_viewport_content(self) -> None:
        self._draw_pick_highlights()
        self._draw_hover_highlight()
        self._draw_triangle()
        self._draw_circle()
        self._draw_target()

    def _draw_triangle(self) -> None:
        points = self._picked_points()

        if points is None:
            return

        first, second, third = points
        color = (*theme_color(theme_config.ACCENT), theme_config.ALPHA_SOFT)
        coords = [
            (first)[:], (second)[:],
            (second)[:], (third)[:],
            (third)[:], (first)[:],
        ]

        draw_lines(coords, color, theme_config.LINE_WIDTH_REGULAR * self.draw_scale, self.navigation_region)

    def _draw_circle(self) -> None:
        circle = self._picked_circle()
        plane = self._picked_plane()

        if circle is None or plane is None:
            return

        center, radius = circle
        tangent = self._circle_tangent(plane, center)
        bitangent = cast(Vector, plane.normal.cross(tangent)).normalized()
        color = (*theme_color(theme_config.ACCENT), theme_config.ALPHA_MEDIUM)

        draw_circle_outline(
            center, tangent, bitangent, radius, color,
            theme_config.LINE_WIDTH_THIN * self.draw_scale, self.navigation_region)

    def _draw_target(self) -> None:
        plane = self._picked_plane()

        if plane is None:
            return

        target = self._resolve_location(plane)

        draw_indicator_point(target, self.draw_scale)

        if not self._get_property_value("align_rotation"):
            return

        draw_indicator_normal(
            target, plane.normal, self._indicator_radius(), self.draw_scale, self.navigation_region)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_three_point_align)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_three_point_align)
