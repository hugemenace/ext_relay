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


from collections.abc import Sequence
from bpy.types import Context, Event
from typing import NamedTuple, TypeVar, cast
from mathutils import Matrix, Quaternion, Vector

from ...common.shortcuts import describe
from ..config import theme as theme_config
from ..preferences.theme import theme_color
from ...common.polling import ctx_edit_object
from ...common.operators import OperatorResult
from ...common.planes import DEGENERATE_EPSILON
from ..core.property_options_list import OptionsList
from ...common.drawing import draw_lines, draw_points
from ...common.view_space import leading_point, winds_counter_clockwise
from .shared_adjust_operator import AdjustOperator, distance_properties
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator
from ...common.meshes import (
    element_indices, elements_share_vertices, selected_face_vertex_indices, vertex_coordinates,
    write_vertex_coordinates,
)


CORNER_COUNT = 4

CORNER_ANCHORS = ("A", "B", "C", "D")

SQUARE_OFFSETS = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))

CENTER_OFFSET = (0.5, 0.5)

ANCHOR_OPTIONS = {
    "A": "A",
    "B": "B",
    "C": "C",
    "D": "D",
    "Center": "CENTER",
}

Value = TypeVar("Value")


class Quad(NamedTuple):
    indices: tuple[int, ...]
    corners: tuple[Vector, ...]
    center: Vector
    axes: tuple[Vector, Vector]
    references: tuple[float, float]
    to_basis: Matrix


def rotated(values: Sequence[Value], offset: int) -> tuple[Value, ...]:
    return tuple(values[(offset + step) % len(values)] for step in range(len(values)))


# A quad's two axes are only perpendicular if it is a rectangle. The basis is
# built from the axes themselves, so scaling a sheared quad keeps its shear.
def quad_basis(axes: tuple[Vector, Vector], factor_u: float, factor_v: float) -> Matrix:
    axis_u, axis_v = axes
    normal = cast(Vector, axis_u.cross(axis_v)).normalized()

    return Matrix(((axis_u * factor_u)[:], (axis_v * factor_v)[:], (normal)[:])).transposed()


# Each axis is the average of the two opposite edges that run in its direction.
def quad_from_corners(indices: Sequence[int], corners: Sequence[Vector]) -> Quad:
    axes = (
        ((corners[1] - corners[0]) + (corners[2] - corners[3])) / 2.0,
        ((corners[3] - corners[0]) + (corners[2] - corners[1])) / 2.0,
    )
    references = (axes[0].length, axes[1].length)

    return Quad(
        tuple(indices), tuple(corners), sum(corners, Vector()) / CORNER_COUNT,
        axes, references, quad_basis(axes, 1.0, 1.0).inverted_safe(),
    )


def build_quad(matrix: Matrix, indices: Sequence[int], coordinates: dict[int, Vector]) -> Quad:
    return quad_from_corners(indices, [matrix @ coordinates[index] for index in indices])


# Scaling a quad along its own axes cannot change its shape, so a trapezoid stays
# a trapezoid. An absolute size therefore rebuilds the corners as a square.
def square_corners(quad: Quad, size: float, anchor: Vector, anchor_offset: tuple[float, float]) -> tuple[Vector, ...]:
    axis_u, axis_v = quad.axes
    normal = cast(Vector, axis_u.cross(axis_v)).normalized()
    tangent = axis_u.normalized()
    bitangent = cast(Vector, normal.cross(tangent))
    origin = anchor - (tangent * anchor_offset[0] + bitangent * anchor_offset[1]) * size

    return tuple(origin + (tangent * across + bitangent * down) * size for across, down in SQUARE_OFFSETS)


# A quad with no area has parallel axes or an axis of zero length, and either one leaves the basis with
# no inverse. The parallel test uses normalized axes, so a small quad is not treated as degenerate.
def quad_is_degenerate(quad: Quad) -> bool:
    axis_u, axis_v = quad.axes

    if any(reference ** 2 < DEGENERATE_EPSILON for reference in quad.references):
        return True

    return cast(Vector, axis_u.normalized().cross(axis_v.normalized())).length_squared < DEGENERATE_EPSILON


# Each quad is reversed if needed so that it turns the same way on screen, then its corners are rotated
# to start from the top left. This puts each anchor at the same corner on screen for every selected quad.
def align_quad_to_view(quad: Quad, from_view: Quaternion) -> Quad:
    indices, corners = quad.indices, quad.corners

    if winds_counter_clockwise(corners, from_view):
        indices, corners = indices[::-1], corners[::-1]

    offset = leading_point(corners, from_view)

    return quad_from_corners(rotated(indices, offset), rotated(corners, offset))


class MESH_OT_relay_set_quad_size(AdjustOperator):
    bl_idname = "mesh.relay_set_quad_size"
    bl_label = "Set Quad Size"
    bl_description = describe("Set the size of each of the selected quads from one of its corners or its center")

    overlay_properties = {
        **distance_properties("Size"),
        "anchor": OptionsList(
            "Anchor", ANCHOR_OPTIONS,
            default=4,
            description="Which point is kept static",
        ),
    }

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self.obj = ctx_edit_object(context)
        faces = selected_face_vertex_indices(self.obj)

        if not faces:
            self.report({"WARNING"}, "Select at least one face")

            return {"CANCELLED"}

        if any(len(face) != CORNER_COUNT for face in faces):
            self.report({"WARNING"}, "Every selected face must be a quad")

            return {"CANCELLED"}

        # Quads that share vertices would each move them to a different
        # position, so the selection is rejected instead of choosing one.
        if elements_share_vertices(faces):
            self.report({"WARNING"}, "The selected quads must not share any vertices")

            return {"CANCELLED"}

        self.original_coordinates = vertex_coordinates(self.obj, element_indices(faces))
        self.quads = [build_quad(self.obj.matrix_world, face, self.original_coordinates) for face in faces]

        if any(quad_is_degenerate(quad) for quad in self.quads):
            self.report({"WARNING"}, "One of the selected quads has no area")

            return {"CANCELLED"}

        return super().invoke(context, event)

    # The view rotation is only available once the modal sets up navigation, which
    # happens after `invoke` builds the quads, so the quads are aligned to the view here.
    def _on_invoke(self, context: Context) -> None:
        super()._on_invoke(context)

        from_view = self.navigation_region_3d.view_rotation.inverted()
        self.quads = [align_quad_to_view(quad, from_view) for quad in self.quads]
        self._set_property_default("distance_absolute", max(max(quad.references) for quad in self.quads))

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        to_local = self.obj.matrix_world.inverted_safe()
        coordinates = {}

        for quad in self.quads:
            for index, corner in zip(quad.indices, self._current_corners(quad), strict=False):
                coordinates[index] = to_local @ corner

        write_vertex_coordinates(self.obj, coordinates)

    def _current_corners(self, quad: Quad) -> tuple[Vector, ...]:
        if self._get_property_value("distance_type") == "ABSOLUTE":
            return square_corners(
                quad, self._get_property_value("distance_absolute"), self._anchor_position(quad), self._anchor_offset()
            )

        return self._grown_corners(quad)

    def _grown_corners(self, quad: Quad) -> tuple[Vector, ...]:
        anchor = self._anchor_position(quad)
        factor_u, factor_v = (self._resolved_length(reference) / reference for reference in quad.references)
        transform = quad_basis(quad.axes, factor_u, factor_v) @ quad.to_basis

        return tuple(anchor + transform @ (corner - anchor) for corner in quad.corners)

    def _anchor_position(self, quad: Quad) -> Vector:
        anchor = self._get_property_value("anchor")

        if anchor == "CENTER":
            return quad.center

        return quad.corners[CORNER_ANCHORS.index(anchor)]

    def _anchor_offset(self) -> tuple[float, float]:
        anchor = self._get_property_value("anchor")

        if anchor == "CENTER":
            return CENTER_OFFSET

        return SQUARE_OFFSETS[CORNER_ANCHORS.index(anchor)]

    def _draw_viewport_content(self) -> None:
        outline_color = (*theme_color(theme_config.NEUTRAL), theme_config.ALPHA_STRONG)
        anchor_color = (*theme_color(theme_config.STATIC), theme_config.ALPHA_FULL)

        corner_coords = []
        outline_coords = []
        anchor_coords = [(self._anchor_position(quad))[:] for quad in self.quads]

        for quad in self.quads:
            corners = self._current_corners(quad)

            for step, corner in enumerate(corners):
                corner_coords.append((corner)[:])
                outline_coords.extend(((corner)[:], (corners[(step + 1) % CORNER_COUNT])[:]))

        draw_lines(
            outline_coords, outline_color, theme_config.LINE_WIDTH_REGULAR * self.draw_scale, self.navigation_region
        )
        draw_points(corner_coords, outline_color, theme_config.DOT_SIZE_SMALL * self.draw_scale)
        draw_points(anchor_coords, anchor_color, theme_config.DOT_SIZE_LARGE * self.draw_scale)


def register() -> None:
    register_modal_operator(MESH_OT_relay_set_quad_size)


def unregister() -> None:
    unregister_modal_operator(MESH_OT_relay_set_quad_size)
