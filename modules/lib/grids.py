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


from math import ceil
from bpy.types import Region
from typing import NamedTuple, Optional, cast
from mathutils import Matrix, Quaternion, Vector

from ...common.drawing import draw_lines
from ..config import theme as theme_config
from ..preferences.theme import theme_color
from ..config import sketch as sketch_config
from ...common.planes import DEGENERATE_EPSILON, Plane, project_onto_plane


FIT_FILL = "FILL"
FIT_WIDTH = "WIDTH"
FIT_HEIGHT = "HEIGHT"

SIZING_COUNT = "COUNT"
SIZING_CELL = "CELL"


class Grid(NamedTuple):
    origin: Vector
    tangent: Vector
    bitangent: Vector
    cell: float
    divisions: tuple[int, int]
    cell_counts: tuple[int, int]


# A grid is divided into a number of cells or into cells of a fixed size. The fit type
# only applies to a number of cells, because only then does the grid have a span to fit.
class Sizing(NamedTuple):
    mode: str
    divisions: int
    cell: float
    fit: str = FIT_FILL


def grid_from_bounds(
    plane: Plane,
    span: tuple[Vector, Vector],
    points: list[Vector],
    sizing: Sizing,
    expand: int,
) -> Optional[Grid]:
    start = project_onto_plane(plane, span[0])
    end = project_onto_plane(plane, span[1])
    direction = end - start

    if direction.length_squared < DEGENERATE_EPSILON or sizing_degenerate(sizing):
        return None

    tangent = direction.normalized()

    if tangent.dot(plane.tangent) < 0:
        tangent = -tangent

    bitangent = cast(Vector, plane.normal.cross(tangent)).normalized()

    along = [(project_onto_plane(plane, point) - plane.origin).dot(tangent) for point in points]
    across = [(project_onto_plane(plane, point) - plane.origin).dot(bitangent) for point in points]

    span_along = max(along) - min(along)
    span_across = max(across) - min(across)

    if span_along < DEGENERATE_EPSILON:
        return None

    cell, cells_along, cells_across = fit_cells(sizing, span_along, span_across)

    origin = plane.origin + tangent * ((min(along) + max(along)) / 2) + bitangent * ((min(across) + max(across)) / 2)

    return Grid(
        origin, tangent, bitangent, cell,
        (cells_along, cells_across),
        (cells_along + expand * 2, cells_across + expand * 2))


def fit_cells(sizing: Sizing, span_along: float, span_across: float) -> tuple[float, int, int]:
    if sizing.mode == SIZING_CELL:
        return sized_cells(sizing.cell, span_along, span_across)

    return divided_cells(sizing.fit, sizing.divisions, span_along, span_across)


def sized_cells(cell: float, span_along: float, span_across: float) -> tuple[float, int, int]:
    cells_along = cells_for_span(span_along, cell)

    if span_across < DEGENERATE_EPSILON:
        return cell, cells_along, cells_along

    return cell, cells_along, cells_for_span(span_across, cell)


def divided_cells(fit: str, divisions: int, span_along: float, span_across: float) -> tuple[float, int, int]:
    if span_across < DEGENERATE_EPSILON or fit == FIT_WIDTH:
        return span_along / divisions, divisions, divisions

    if fit == FIT_HEIGHT:
        return span_across / divisions, divisions, divisions

    cell = span_along / divisions

    return cell, divisions, round(span_across / cell) or divisions


# A small tolerance keeps float error from rounding a whole number of cells up to one more.
# The count is capped, because a small cell over a long span would give too many cells.
def cells_for_span(span: float, cell: float) -> int:
    cells = ceil(span / cell - sketch_config.CELL_FIT_TOLERANCE)

    return min(max(cells, 1), sketch_config.MAXIMUM_DIVISIONS)


def sizing_degenerate(sizing: Sizing) -> bool:
    if sizing.mode == SIZING_CELL:
        return sizing.cell < DEGENERATE_EPSILON

    return sizing.divisions < 1


def grid_from_plane(plane: Plane, size: float, sizing: Sizing, expand: int) -> Optional[Grid]:
    if size < DEGENERATE_EPSILON or sizing_degenerate(sizing):
        return None

    cell, cells = plane_cells(sizing, size)
    bitangent = cast(Vector, plane.normal.cross(plane.tangent)).normalized()

    return Grid(
        plane.origin, plane.tangent, bitangent, cell,
        (cells, cells),
        (cells + expand * 2, cells + expand * 2))


# A free grid is centred on the 3D cursor instead of a pick, so fixed-size cells extend
# it evenly on both sides. The requested size is a minimum, rounded up to whole cells.
def plane_cells(sizing: Sizing, size: float) -> tuple[float, int]:
    if sizing.mode == SIZING_CELL:
        return sizing.cell, cells_for_span(size, sizing.cell)

    return size / sizing.divisions, sizing.divisions


def grid_normal(grid: Grid) -> Vector:
    return cast(Vector, grid.tangent.cross(grid.bitangent)).normalized()


def grid_rotation(grid: Grid) -> Quaternion:
    basis = Matrix(((grid.tangent)[:], (grid.bitangent)[:], (grid_normal(grid))[:])).transposed()

    return basis.to_quaternion().normalized()


def snap_to_grid(grid: Grid, point: Vector) -> Optional[Vector]:
    offset = point - grid.origin
    along = nearest_grid_line(grid.cell, grid.cell_counts[0], offset.dot(grid.tangent))
    across = nearest_grid_line(grid.cell, grid.cell_counts[1], offset.dot(grid.bitangent))

    if along is None or across is None:
        return None

    return grid.origin + grid.tangent * along + grid.bitangent * across


def nearest_grid_line(cell: float, count: int, distance: float) -> Optional[float]:
    extent = cell * count / 2
    index = round((distance + extent) / cell)

    if index < 0 or index > count:
        return None

    return cell * index - extent


# This returns how many rings of cells the grid must grow by to
# reach the point, or zero if the point is already inside the grid.
def expansion_for_point(grid: Grid, point: Vector) -> int:
    offset = point - grid.origin
    along = axis_expansion(grid.cell, grid.cell_counts[0], offset.dot(grid.tangent))
    across = axis_expansion(grid.cell, grid.cell_counts[1], offset.dot(grid.bitangent))

    return max(along, across)


def axis_expansion(cell: float, count: int, distance: float) -> int:
    return max(ceil(abs(distance) / cell - count / 2), 0)


def grid_line_coords(grid: Grid) -> list[tuple[float, ...]]:
    coords = []
    extent_along = grid.cell * grid.cell_counts[0] / 2
    extent_across = grid.cell * grid.cell_counts[1] / 2

    for index in range(grid.cell_counts[0] + 1):
        base = grid.origin + grid.tangent * (grid.cell * index - extent_along)
        coords.append((base - grid.bitangent * extent_across)[:])
        coords.append((base + grid.bitangent * extent_across)[:])

    for index in range(grid.cell_counts[1] + 1):
        base = grid.origin + grid.bitangent * (grid.cell * index - extent_across)
        coords.append((base - grid.tangent * extent_along)[:])
        coords.append((base + grid.tangent * extent_along)[:])

    return coords


def grid_region_coords(grid: Grid, cells: tuple[int, int]) -> list[tuple[float, ...]]:
    tangent = grid.tangent * (grid.cell * cells[0] / 2)
    bitangent = grid.bitangent * (grid.cell * cells[1] / 2)
    corners = [
        grid.origin - tangent - bitangent,
        grid.origin + tangent - bitangent,
        grid.origin + tangent + bitangent,
        grid.origin - tangent + bitangent,
    ]

    return [corners[index - offset][:] for index in range(4) for offset in (0, 1)]


def draw_grid(grid: Grid, scale: float, region: Region) -> None:
    accent = theme_color(theme_config.ACCENT)

    lines = (*accent, theme_config.ALPHA_DIM)
    calibration = (*accent, theme_config.ALPHA_STRONG)

    draw_lines(grid_line_coords(grid), lines, theme_config.LINE_WIDTH_FINE * scale, region)
    draw_lines(
        grid_region_coords(grid, grid.divisions), calibration,
        theme_config.LINE_WIDTH_THIN * scale, region)
