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


from typing import NamedTuple
from collections.abc import Sequence
from bpy.types import Context, Event, Object
from mathutils import Matrix, Quaternion, Vector

from ..core.property import Property
from ..config import theme as theme_config
from ..preferences.theme import theme_color
from ...common.polling import ctx_edit_object
from ...common.view_space import leading_score
from ...common.operators import OperatorResult
from ...common.planes import DEGENERATE_EPSILON
from ..core.property_options_list import OptionsList
from ...common.drawing import draw_lines, draw_points
from .shared_adjust_operator import AdjustOperator, distance_properties
from ...common.meshes import element_indices, vertex_coordinates, write_vertex_coordinates


# Each anchor splits the change in distance between the two ends. The start moves by the first factor
# and the end by the second, and the anchored end has a factor of zero so that it does not move.
ANCHOR_FACTORS = {
    "START": (0.0, 1.0),
    "END": (-1.0, 0.0),
    "CENTER": (-0.5, 0.5),
}

ANCHOR_POSITIONS = {
    "START": 0.0,
    "END": 1.0,
    "CENTER": 0.5,
}


class Span(NamedTuple):
    start_index: int
    end_index: int
    start: Vector
    end: Vector
    direction: Vector
    length: float


def span_properties(label: str) -> dict[str, Property]:
    return {
        **distance_properties(label),
        "anchor": OptionsList(
            "Anchor", {"Start": "START", "End": "END", "Center": "CENTER"},
            default=2,
            description="Which point is kept static",
        ),
    }


def span_from_endpoints(start_index: int, end_index: int, start: Vector, end: Vector) -> Span:
    vector = end - start

    return Span(start_index, end_index, start, end, vector.normalized(), vector.length)


def build_spans(matrix: Matrix, pairs: Sequence[tuple[int, int]], coordinates: dict[int, Vector]) -> list[Span]:
    return [
        span_from_endpoints(start_index, end_index, matrix @ coordinates[start_index], matrix @ coordinates[end_index])
        for start_index, end_index in pairs
    ]


def span_is_degenerate(span: Span) -> bool:
    return span.length ** 2 < DEGENERATE_EPSILON


# The order of an edge's vertices in the mesh has nothing to do with the screen, so each span is reversed if
# needed to start at the end nearer the top left. The start is then on the same side for every selected edge.
def align_span_to_view(span: Span, from_view: Quaternion) -> Span:
    if leading_score(span.start, from_view) <= leading_score(span.end, from_view):
        return span

    return span_from_endpoints(span.end_index, span.start_index, span.end, span.start)


class SpanOperator(AdjustOperator):
    DEGENERATE_WARNING = ""

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self.obj = ctx_edit_object(context)
        pairs = self._resolve_pairs(self.obj)

        if pairs is None:
            return {"CANCELLED"}

        self.original_coordinates = vertex_coordinates(self.obj, element_indices(pairs))
        self.spans = build_spans(self.obj.matrix_world, pairs, self.original_coordinates)

        if any(span_is_degenerate(span) for span in self.spans):
            self.report({"WARNING"}, self.DEGENERATE_WARNING)

            return {"CANCELLED"}

        return super().invoke(context, event)

    def _resolve_pairs(self, obj: Object) -> list[tuple[int, int]] | None:
        raise NotImplementedError

    def _on_invoke(self, context: Context) -> None:
        super()._on_invoke(context)

        from_view = self.navigation_region_3d.view_rotation.inverted()
        self.spans = [align_span_to_view(span, from_view) for span in self.spans]
        # The absolute distance starts at the longest span's length, so a single edge starts at its
        # own length and nothing moves. If the spans have different lengths, the longest one is used.
        self._set_property_default("distance_absolute", max(span.length for span in self.spans))

    # Every change is measured from the vertex positions at invoke, not from the
    # previous change, so that changes do not add up from one event to the next.
    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        to_local = self.obj.matrix_world.inverted_safe()
        coordinates = {}

        for span in self.spans:
            start, end = self._current_endpoints(span)
            coordinates[span.start_index] = to_local @ start
            coordinates[span.end_index] = to_local @ end

        write_vertex_coordinates(self.obj, coordinates)

    def _current_endpoints(self, span: Span) -> tuple[Vector, Vector]:
        start_factor, end_factor = ANCHOR_FACTORS[self._get_property_value("anchor")]
        movement = span.direction * self._resolved_delta(span.length)

        return span.start + movement * start_factor, span.end + movement * end_factor

    def _anchor_position(self, span: Span) -> Vector:
        return span.start.lerp(span.end, ANCHOR_POSITIONS[self._get_property_value("anchor")])

    def _draw_viewport_content(self) -> None:
        span_color = (*theme_color(theme_config.NEUTRAL), theme_config.ALPHA_STRONG)
        anchor_color = (*theme_color(theme_config.STATIC), theme_config.ALPHA_FULL)

        endpoint_coords = []
        anchor_coords = [(self._anchor_position(span))[:] for span in self.spans]

        for span in self.spans:
            start, end = self._current_endpoints(span)
            endpoint_coords.extend(((start)[:], (end)[:]))

        draw_lines(
            endpoint_coords, span_color, theme_config.LINE_WIDTH_REGULAR * self.draw_scale, self.navigation_region
        )
        draw_points(endpoint_coords, span_color, theme_config.DOT_SIZE_SMALL * self.draw_scale)
        # If the anchor is at the start or the end, its dot is on top of an end dot.
        # The larger anchor dot is drawn last so that it covers the end dot completely.
        draw_points(anchor_coords, anchor_color, theme_config.DOT_SIZE_LARGE * self.draw_scale)
