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


from typing import Any, Optional
from mathutils import Matrix, Vector
from bpy.types import Context, Event
from bmesh.types import BMEdge, BMVert

from ..lib.operators import describe
from ...common.picking import mouse_ray
from ..core.property_toggle import Toggle
from ..core.property_static import Static
from ..config import theme as theme_config
from ..core.property_numeric import Numeric
from ..preferences.theme import theme_color
from ..config import sketch as sketch_config
from ...common.operators import OperatorResult
from ..lib.highlights import draw_element_highlight
from ..core.property_options_list import OptionsList
from ...common.arrangements import EMPTY_ARRANGEMENT, Arrangement
from ..lib.indicators import draw_plane_indicator, indicator_radius
from ...common.viewports import hide_viewport_guides, set_overlay_state
from ...common.drawing import draw_lines, draw_points, draw_polygon_fill
from ...common.objects import bounds_center, create_mesh_object, select_only
from ...common.planes import Plane, plane_facing_view, plane_from_matrix, ray_plane_intersection
from ..core.base_modal_operator import BaseModalOperator, register_modal_operator, unregister_modal_operator
from ...common.polling import (
    IN_OBJECT_MODE, ctx_active_object, ctx_active_object_of_type, ctx_has_no_objects_selected,
    ctx_has_strict_single_selected_object, poll_with_message,
)
from ..lib.grids import (
    FIT_FILL, FIT_HEIGHT, FIT_WIDTH, Grid, SIZING_CELL, SIZING_COUNT, Sizing, draw_grid, expansion_for_point,
    grid_from_bounds, grid_from_plane, grid_rotation, snap_to_grid,
)
from ..lib.sketches import (
    EMPTY_SKETCH, SHAPE_LINE, SHAPE_PATH, SHAPE_POINT, SHAPE_QUAD, Sketch, extend_sketch, points_coincide,
    resolve_sketch, settle_sketch, sketch_mesh_data, sketch_preview_lines,
)


SHAPE_OBJECT_NAME = "Shape"

ORIGIN_AUTOMATIC = "Automatic"
ORIGIN_MANUAL = "Manual"

CALIBRATE = "CALIBRATE"
DRAW = "DRAW"


def count_label(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


class OBJECT_OT_relay_draw_shape(BaseModalOperator):
    bl_idname = "object.relay_draw_shape"
    bl_label = "Draw Shape"
    bl_description = describe("Draw a shape on a grid at the 3D cursor, optionally calibrated to a selected mesh")

    CURSOR_PICKING = True
    VIEWPORT_DRAWING = True

    STAGES = {CALIBRATE: "Calibrate", DRAW: "Draw"}

    overlay_properties = {
        "pick": Static(
            "Calibration", "Nothing",
            description="Click up to two edges, or four vertices, then press Enter",
            stage=CALIBRATE,
        ),
        "size": Numeric(
            "Grid Size", 1.0,
            step=0.1, fine_step=0.01, min=0.01, unit="LENGTH",
            mouse_sensitivity_scalar=5.0,
            stage=CALIBRATE, retain_when_hidden=True,
        ),
        "sizing": OptionsList(
            "Divide By", {"Count": SIZING_COUNT, "Size": SIZING_CELL},
            description="How the grid is divided",
            stage=CALIBRATE, retain_when_hidden=True,
        ),
        "divisions": Numeric(
            "Divisions", 4,
            step=2, fine_step=1, min=1, max=sketch_config.MAXIMUM_DIVISIONS, mouse_stepped=True, integer=True,
            visible_when=lambda values: values["sizing"] == SIZING_COUNT,
            stage=CALIBRATE, retain_when_hidden=True,
        ),
        "cell_size": Numeric(
            "Cell Size", 0.1,
            step=0.05, fine_step=0.005, min=0.001, unit="LENGTH",
            mouse_sensitivity_scalar=2.0,
            description="The exact size of every cell",
            visible_when=lambda values: values["sizing"] == SIZING_CELL,
            stage=CALIBRATE, retain_when_hidden=True,
        ),
        "expand": Numeric(
            "Expand", 0,
            step=1, fine_step=1, min=0, max=sketch_config.MAXIMUM_EXPAND, mouse_stepped=True, integer=True,
            stage=CALIBRATE, retain_when_hidden=True,
        ),
        "fit": OptionsList(
            "Fit Type", {"Fill": FIT_FILL, "Width": FIT_WIDTH, "Height": FIT_HEIGHT},
            visible_when=lambda values: values["sizing"] == SIZING_COUNT,
            stage=CALIBRATE, retain_when_hidden=True,
        ),
        "origin": Static(
            "Origin Placement", ORIGIN_AUTOMATIC,
            description="Alt-click a grid point to place the object's origin there",
            stage=DRAW,
        ),
        "shape": OptionsList(
            "Shape",
            {"Point": SHAPE_POINT, "Line": SHAPE_LINE, "Path": SHAPE_PATH, "Quad": SHAPE_QUAD},
            default=2, stage=DRAW, retain_when_hidden=True,
        ),
        "fill": Toggle(
            "Fill Regions", True,
            description="Fill every region the drawing closes off",
            stage=DRAW, retain_when_hidden=True,
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = ("size", "divisions", "cell_size")

    # The operator works with a single selected mesh, which calibrates the
    # grid, or with nothing selected. Any other selection is rejected.
    @classmethod
    def poll(cls, context: Context) -> bool:
        if not poll_with_message(cls, context, *IN_OBJECT_MODE):
            return False

        if ctx_has_no_objects_selected(context):
            return True

        return poll_with_message(
            cls, context,
            (ctx_has_strict_single_selected_object, "Select a single object, or nothing at all"),
            ((ctx_active_object_of_type, ["MESH"]), "The selected object must be a mesh"),
        )

    def _on_invoke(self, context: Context) -> None:
        self.viewport_guides = hide_viewport_guides(self.draw_area)
        self.free_grid = ctx_has_no_objects_selected(context)
        self.plane = self._invoke_plane(context)
        self.picked_edges: list[BMEdge] = []
        self.picked_verts: list[BMVert] = []
        self.grid: Optional[Grid] = None
        self.expand_reach = 0
        self.sketch = EMPTY_SKETCH
        self.sketch_history: list[Sketch] = []
        self.resolved = EMPTY_ARRANGEMENT
        self.hover_point: Optional[Vector] = None
        self.origin_point: Optional[Vector] = None

        if self.free_grid:
            self._narrow_to_free_grid()
            self._init_picking_without_object()
        else:
            self._narrow_to_calibrated_grid()
            self._init_picking(context, ctx_active_object(context))

    # With a selection, the plane comes from the 3D cursor's matrix, and the grid is calibrated
    # against the selected geometry. With nothing selected, the plane faces the view at the 3D cursor.
    def _invoke_plane(self, context: Context) -> Plane:
        assert context.scene is not None

        if self.free_grid:
            return plane_facing_view(context.scene.cursor.location, self.navigation_region_3d.view_rotation)

        return plane_from_matrix(context.scene.cursor.matrix)

    def _narrow_to_free_grid(self) -> None:
        self.properties_state.pop("pick")
        self.properties_state.pop("fit")

    def _narrow_to_calibrated_grid(self) -> None:
        self.properties_state.pop("size")

    # A face has no two points to calibrate against, and picking returns a face whenever the cursor is
    # away from an edge. Faces are ignored, so a click away from an edge keeps the current calibration.
    def _calibration_hit(self, event: Event) -> Optional[tuple[str, Any]]:
        hit = self._pick_at(event)

        if hit is None or hit[0] == "FACE":
            return None

        return hit

    def _on_pick(self, context: Context, event: Event) -> None:
        if self._at_stage(CALIBRATE):
            self._pick_calibration(event)
        else:
            self._place_point(event)

        self._refresh_state()

    def _on_alternate_pick(self, context: Context, event: Event) -> None:
        if self._at_stage(DRAW):
            self._place_origin(event)
            self._refresh_state()

    def _pick_calibration(self, event: Event) -> None:
        hit = self._calibration_hit(event)

        if hit is None:
            return

        kind, element = hit

        if kind == "VERT":
            self._pick_vertex(element)
        else:
            self._pick_edge(element)

    def _pick_edge(self, edge: BMEdge) -> None:
        self.picked_verts = []

        if edge in self.picked_edges:
            self.picked_edges.remove(edge)
        elif len(self.picked_edges) < sketch_config.MAXIMUM_EDGES:
            self.picked_edges.append(edge)

    def _pick_vertex(self, vert: BMVert) -> None:
        self.picked_edges = []

        if vert in self.picked_verts:
            self.picked_verts.remove(vert)
        elif len(self.picked_verts) < sketch_config.MAXIMUM_VERTS:
            self.picked_verts.append(vert)

    def _active_shape(self) -> str:
        return self._get_property_value("shape")

    def _place_point(self, event: Event) -> None:
        point = self._reach_grid_point(event)
        grid = self.grid

        if point is None or grid is None:
            return

        extended = extend_sketch(
            self.sketch, point, grid.cell, self._active_shape(), (grid.tangent, grid.bitangent))

        if extended is self.sketch:
            return

        self.sketch_history.append(self.sketch)
        self.sketch = extended
        self._keep_reach()

    def _place_origin(self, event: Event) -> None:
        assert self.grid is not None
        point = self._grid_point_at(event)

        if point is None:
            return

        if self.origin_point is not None and points_coincide(self.origin_point, point, self.grid.cell):
            self.origin_point = None

            return

        self.origin_point = point

    # Right-click steps back instead of ending the operator. An unfinished line or quad only has
    # its first corner placed, so that click is undone. A path keeps all its points and just ends.
    def _on_retract(self, context: Context) -> bool:
        if not self._at_stage(DRAW):
            return False

        if not self.sketch.chain:
            return True

        if self._active_shape() == SHAPE_PATH:
            self.sketch = settle_sketch(self.sketch)
        else:
            self._undo_draw()

        self._refresh_state()

        return True

    def _on_undo(self, context: Context) -> None:
        if self._at_stage(DRAW):
            self._undo_draw()
        else:
            self._undo_calibration()

        self._refresh_state()

    # Undo removes the drawn shape one click at a time, and undoing past the first click goes back to the
    # calibrate stage. The picks are kept, so the calibration can be adjusted and the shape drawn again.
    def _undo_draw(self) -> None:
        if self.sketch_history:
            self.sketch = self.sketch_history.pop()

            return

        self._set_stage(CALIBRATE)

    def _undo_calibration(self) -> None:
        if self.picked_edges:
            self.picked_edges.pop()
        elif self.picked_verts:
            self.picked_verts.pop()

        self.hover_point = None

    def _grid_point_at(self, event: Event) -> Optional[Vector]:
        hit = self._plane_point_at(event)

        if hit is None or self.grid is None:
            return None

        return snap_to_grid(self.grid, hit)

    def _plane_point_at(self, event: Event) -> Optional[Vector]:
        origin, direction = mouse_ray(self.navigation_region, self.navigation_region_3d, self._pick_coord(event))

        return ray_plane_intersection(self.plane, origin, direction)

    # While a shape is unfinished, the cursor can go past the edge of the grid. The grid grows to reach the cursor, and
    # a placed point keeps that growth. If the cursor moves back inside without placing a point, the grid shrinks again.
    def _reach_grid_point(self, event: Event) -> Optional[Vector]:
        hit = self._plane_point_at(event)

        if hit is None:
            return None

        self._hold_reach(hit)

        if self.grid is None:
            return None

        return snap_to_grid(self.grid, hit)

    def _hold_reach(self, hit: Vector) -> None:
        reach = self._reach_for_point(hit)

        if reach == self.expand_reach:
            return

        self.expand_reach = reach
        self._refresh_state()

    def _reach_for_point(self, hit: Vector) -> int:
        expand = int(self._get_property_value("expand"))
        grid = self._build_grid(expand)

        if grid is None or not self.sketch.chain:
            return 0

        return min(expansion_for_point(grid, hit), sketch_config.MAXIMUM_EXPAND - expand)

    def _keep_reach(self) -> None:
        if not self.expand_reach:
            return

        self._set_property_value("expand", int(self._get_property_value("expand")) + self.expand_reach)
        self.expand_reach = 0

    # If no shape is in progress, the grid goes back to its own size. Undo, an ended
    # path and a finished line all call this, so the growth only needs to be reset here.
    def _refresh_state(self) -> None:
        if not self.sketch.chain:
            self.expand_reach = 0

        self.grid = self._resolve_grid()
        self.resolved = self._build_arrangement()

        if not self.free_grid:
            self.set_resolved_value("pick", self._pick_label())

        self.set_resolved_value("origin", self._origin_label())

    def _pick_label(self) -> str:
        if self.picked_edges:
            return count_label(len(self.picked_edges), "edge", "edges")

        if self.picked_verts:
            return count_label(len(self.picked_verts), "vertex", "vertices")

        return "Nothing"

    def _origin_label(self) -> str:
        if self.origin_point is None:
            return ORIGIN_AUTOMATIC

        return ORIGIN_MANUAL

    # In the calibrate stage the hover is the mesh element under the cursor, and in the draw
    # stage it is the grid point. The other one is cleared, so only one highlight is shown.
    def _on_mouse_move(self, context: Context, event: Event) -> bool:
        if self._at_stage(CALIBRATE):
            self.hover = self._calibration_hit(event)
            self.hover_point = None
        else:
            self.hover = None
            self.hover_point = self._reach_grid_point(event)

        return True

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        # Changing the shape keeps everything drawn so far, and any unfinished
        # path is ended where it is. Everything after that uses the new shape.
        if "shape" in changed:
            self.sketch = settle_sketch(self.sketch)

        self._refresh_state()

    def _calibration_geometry(self) -> Optional[tuple[tuple[Vector, Vector], list[Vector]]]:
        matrix = self.pick_object.matrix_world

        if self.picked_edges:
            points = [matrix @ vert.co for edge in self.picked_edges for vert in edge.verts]
            first, second = self.picked_edges[0].verts

            return (matrix @ first.co, matrix @ second.co), points

        if len(self.picked_verts) >= sketch_config.MINIMUM_POINTS:
            points = [matrix @ vert.co for vert in self.picked_verts]

            return (points[0], points[1]), points

        return None

    def _resolve_grid(self) -> Optional[Grid]:
        return self._build_grid(int(self._get_property_value("expand")) + self.expand_reach)

    def _build_grid(self, expand: int) -> Optional[Grid]:
        if self.free_grid:
            return grid_from_plane(self.plane, self._get_property_value("size"), self._sizing(), expand)

        geometry = self._calibration_geometry()

        if geometry is None:
            return None

        span, points = geometry

        return grid_from_bounds(self.plane, span, points, self._sizing(), expand)

    def _sizing(self) -> Sizing:
        fit = FIT_FILL if self.free_grid else self._get_property_value("fit")

        return Sizing(
            self._get_property_value("sizing"),
            int(self._get_property_value("divisions")),
            self._get_property_value("cell_size"), fit)

    def _build_arrangement(self) -> Arrangement:
        grid = self.grid

        if grid is None:
            return EMPTY_ARRANGEMENT

        return resolve_sketch(
            self.sketch, (grid.tangent, grid.bitangent), grid.cell, self._get_property_value("fill"))

    # In the calibrate stage, Enter moves on to the draw stage, and only a second Enter
    # creates the drawn shape. Each stage checks its own requirements before moving on.
    def _finish(self, context: Context) -> OperatorResult:
        if self._at_stage(CALIBRATE):
            return self._confirm_calibration(context)

        return self._confirm_shape(context)

    def _confirm_calibration(self, context: Context) -> OperatorResult:
        if self.grid is None:
            self.report({"WARNING"}, "Pick up to two edges, or four vertices apart on the plane")

            return {"RUNNING_MODAL"}

        self._set_stage(DRAW)
        self._refresh_state()

        return self._redraw(context)

    def _confirm_shape(self, context: Context) -> OperatorResult:
        if not self.sketch.points:
            self.report({"WARNING"}, "Click a grid point to place the shape")

            return {"RUNNING_MODAL"}

        return super()._finish(context)

    # The object's rotation comes from the grid, so the shape lies flat in its local XY
    # plane. Its origin is where an Alt-click placed it, or else at the centre of the
    # drawn bounds. Either way, a later extrude or mirror lines up with the grid's axes.
    def _on_finish(self, context: Context) -> None:
        assert self.grid is not None

        matrix = Matrix.LocRotScale((self.plane.origin)[:], grid_rotation(self.grid), (1.0, 1.0, 1.0))
        matrix_inverted = matrix.inverted()
        verts, edges, faces = sketch_mesh_data(self.resolved, matrix_inverted)
        center = self._origin_center(matrix_inverted, verts)

        matrix.translation = matrix @ center
        verts = [vert - center for vert in verts]
        assert context.collection is not None
        obj = create_mesh_object(SHAPE_OBJECT_NAME, matrix, verts, edges, faces, context.collection)

        select_only(context, [obj])

    def _origin_center(self, matrix_inverted: Matrix, verts: list[Vector]) -> Vector:
        if self.origin_point is None:
            return bounds_center(verts)

        return matrix_inverted @ self.origin_point

    def _teardown(self, context: Context) -> None:
        set_overlay_state(self.draw_area, self.viewport_guides)

        super()._teardown(context)

    def _draw_viewport_content(self) -> None:
        self._draw_pick_highlights()

        if self.grid is not None:
            draw_grid(self.grid, self.draw_scale, self.navigation_region)

        if self._at_stage(CALIBRATE):
            self._draw_hover_highlight()

            if self.grid is None:
                self._draw_plane()

            return

        self._draw_sketch()
        self._draw_sketch_hover()
        self._draw_origin()

    def _draw_pick_highlights(self) -> None:
        for edge in self.picked_edges:
            self._draw_highlight("EDGE", edge)

        for vert in self.picked_verts:
            self._draw_highlight("VERT", vert)

    def _draw_highlight(self, kind: str, element: Any) -> None:
        draw_element_highlight(self.pick_object, kind, element, 1.0, self.draw_scale, self.navigation_region)

    def _draw_sketch(self) -> None:
        points = self.resolved.points
        neutral = theme_color(theme_config.NEUTRAL)
        fill = (*neutral, theme_config.ALPHA_FILL)
        color = (*neutral, theme_config.ALPHA_STRONG)

        for loop in self.resolved.faces:
            draw_polygon_fill([points[index] for index in loop], fill)

        coords = [(points[index])[:] for edge in self.resolved.edges for index in edge]

        if coords:
            draw_lines(coords, color, theme_config.LINE_WIDTH_REGULAR * self.draw_scale, self.navigation_region)

        if points:
            draw_points([(point)[:] for point in points], color, theme_config.DOT_SIZE_MEDIUM * self.draw_scale)

    def _draw_origin(self) -> None:
        if self.origin_point is None:
            return

        color = (*theme_color(theme_config.STATIC), theme_config.ALPHA_FULL)

        draw_points([(self.origin_point)[:]], color, theme_config.DOT_SIZE_LARGE * self.draw_scale)

    def _draw_sketch_hover(self) -> None:
        if self.grid is None or self.hover_point is None or self.navigation_active:
            return

        color = (*theme_color(theme_config.NEUTRAL), theme_config.ALPHA_SOFT)
        lines = sketch_preview_lines(
            self.sketch, self.hover_point, self.grid.cell, self._active_shape(),
            (self.grid.tangent, self.grid.bitangent))

        if lines:
            draw_lines(
                [(point)[:] for point in lines], color,
                theme_config.LINE_WIDTH_REGULAR * self.draw_scale, self.navigation_region)

        draw_points([(self.hover_point)[:]], color, theme_config.DOT_SIZE_MEDIUM * self.draw_scale)

    def _draw_plane(self) -> None:
        radius = indicator_radius(self.navigation_region_3d)

        draw_plane_indicator(self.plane, radius, self.draw_scale, self.navigation_region)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_draw_shape)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_draw_shape)
