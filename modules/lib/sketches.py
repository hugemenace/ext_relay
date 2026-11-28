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
from mathutils import Matrix, Vector

from ..config import sketch as sketch_config
from ...common.arrangements import Arrangement, loop_pairs, resolve_arrangement


SHAPE_POINT = "POINT"
SHAPE_LINE = "LINE"
SHAPE_PATH = "PATH"
SHAPE_QUAD = "QUAD"


class Sketch(NamedTuple):
    points: tuple[Vector, ...]
    edges: tuple[tuple[int, int], ...]
    chain: tuple[int, ...]


EMPTY_SKETCH = Sketch((), (), ())


def points_coincide(first: Vector, second: Vector, cell: float) -> bool:
    return (first - second).length_squared <= (cell * sketch_config.MERGE_TOLERANCE_FRACTION) ** 2


def sketch_point_index(sketch: Sketch, point: Vector, cell: float) -> int | None:
    for index, existing in enumerate(sketch.points):
        if points_coincide(existing, point, cell):
            return index

    return None


# Each shape takes a click and returns the new sketch. A point is placed on its own, and a line or a quad
# ends on its second click. Only a path continues, until a click is on a point that is already placed.
def extend_sketch(sketch: Sketch, point: Vector, cell: float, shape: str, axes: tuple[Vector, Vector]) -> Sketch:
    if shape == SHAPE_POINT:
        return place_loose_point(sketch, point, cell)

    if shape == SHAPE_LINE:
        return place_line_point(sketch, point, cell)

    if shape == SHAPE_QUAD:
        return place_quad_corner(sketch, point, cell, axes)

    return place_chain_point(sketch, point, cell)


def place_loose_point(sketch: Sketch, point: Vector, cell: float) -> Sketch:
    if sketch_point_index(sketch, point, cell) is not None:
        return sketch

    return Sketch(sketch.points + (point.copy(),), sketch.edges, ())


def place_line_point(sketch: Sketch, point: Vector, cell: float) -> Sketch:
    extended = place_chain_point(sketch, point, cell)

    if len(extended.chain) < sketch_config.LINE_POINTS:
        return extended

    return extended._replace(chain=())


# A click on the last point of the path ends the path and leaves it open. A click on an earlier point
# adds the edge that closes the loop. Either way the path ends, so the next click starts a new one.
def place_chain_point(sketch: Sketch, point: Vector, cell: float) -> Sketch:
    if not sketch.chain:
        return anchor_sketch_point(sketch, point, cell)

    index = sketch_point_index(sketch, point, cell)

    if index is None:
        return append_sketch_point(sketch, point)

    if index == sketch.chain[-1]:
        return settle_sketch(sketch)

    return close_sketch_chain(sketch, index)


def place_quad_corner(sketch: Sketch, point: Vector, cell: float, axes: tuple[Vector, Vector]) -> Sketch:
    if not sketch.chain:
        return anchor_sketch_point(sketch, point, cell)

    corners = quad_corners(sketch.points[sketch.chain[0]], point, cell, axes)

    if corners is None:
        return sketch

    return add_sketch_loop(sketch, corners, cell)


def anchor_sketch_point(sketch: Sketch, point: Vector, cell: float) -> Sketch:
    index = sketch_point_index(sketch, point, cell)

    if index is None:
        return append_sketch_point(sketch, point)

    return sketch._replace(chain=(index,))


def append_sketch_point(sketch: Sketch, point: Vector) -> Sketch:
    index = len(sketch.points)
    edges = sketch.edges if not sketch.chain else sketch.edges + ((sketch.chain[-1], index),)

    return Sketch(sketch.points + (point.copy(),), edges, sketch.chain + (index,))


def sketch_with_point(sketch: Sketch, point: Vector, cell: float) -> tuple[Sketch, int]:
    index = sketch_point_index(sketch, point, cell)

    if index is not None:
        return sketch, index

    return sketch._replace(points=sketch.points + (point.copy(),)), len(sketch.points)


# The two clicks are opposite corners, and the grid axes give the other two. If the clicks
# share a row or a column, the quad would have no area, so no corners are returned.
def quad_corners(start: Vector, end: Vector, cell: float, axes: tuple[Vector, Vector]) -> tuple[Vector, ...] | None:
    tolerance = (cell * sketch_config.MERGE_TOLERANCE_FRACTION) ** 2
    span = end - start
    along = axes[0] * span.dot(axes[0])
    across = axes[1] * span.dot(axes[1])

    if along.length_squared <= tolerance or across.length_squared <= tolerance:
        return None

    return (start, start + along, start + along + across, start + across)


def add_sketch_loop(sketch: Sketch, corners: tuple[Vector, ...], cell: float) -> Sketch:
    indices = []

    for corner in corners:
        sketch, index = sketch_with_point(sketch, corner, cell)
        indices.append(index)

    edges = sketch.edges

    for first, second in loop_pairs(tuple(indices)):
        edges = connected_edges(edges, first, second)

    return Sketch(sketch.points, edges, ())


def close_sketch_chain(sketch: Sketch, index: int) -> Sketch:
    return Sketch(sketch.points, connected_edges(sketch.edges, sketch.chain[-1], index), ())


def connected_edges(edges: tuple[tuple[int, int], ...], first: int, second: int) -> tuple[tuple[int, int], ...]:
    if any({first, second} == set(edge) for edge in edges):
        return edges

    return edges + ((first, second),)


def settle_sketch(sketch: Sketch) -> Sketch:
    return sketch._replace(chain=())


def sketch_preview_lines(
    sketch: Sketch,
    point: Vector,
    cell: float,
    shape: str,
    axes: tuple[Vector, Vector],
) -> list[Vector]:
    if not sketch.chain or shape == SHAPE_POINT:
        return []

    if shape == SHAPE_QUAD:
        corners = quad_corners(sketch.points[sketch.chain[0]], point, cell, axes)

        if corners is None:
            return []

        return loop_lines(corners)

    return [sketch.points[sketch.chain[-1]], point]


def loop_lines(corners: tuple[Vector, ...]) -> list[Vector]:
    return [corners[index - offset] for index in range(len(corners)) for offset in (0, 1)]


# The sketch only records the clicked points and edges, and the topology is worked out from them each time.
# Crossings, merged points and enclosed faces are all derived, so none of them is tracked while drawing.
def resolve_sketch(sketch: Sketch, axes: tuple[Vector, Vector], cell: float, fill: bool) -> Arrangement:
    return resolve_arrangement(sketch.points, sketch.edges, axes, cell, fill)


# `from_pydata` creates the edges for each face automatically, so
# face edges are not included in the edge list to avoid duplicates.
def sketch_mesh_data(
    arrangement: Arrangement,
    matrix_inverted: Matrix,
) -> tuple[list[Vector], list[tuple[int, int]], list[tuple[int, ...]]]:
    covered = {frozenset(pair) for loop in arrangement.faces for pair in loop_pairs(loop)}
    edges = [edge for edge in arrangement.edges if frozenset(edge) not in covered]

    return [matrix_inverted @ point for point in arrangement.points], edges, list(arrangement.faces)
