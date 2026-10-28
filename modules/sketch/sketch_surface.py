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


import bpy

from math import radians
from mathutils import Vector
from bpy.types import Context, Event
from typing import Any, Optional, Union
from bmesh.types import BMEdge, BMFace, BMVert

from ..lib.operators import describe
from ..core.property_static import Static
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..config import picking as picking_config
from ...common.operators import OperatorResult
from ..lib.highlights import draw_element_highlight
from ..lib.indicators import draw_plane_indicator, indicator_radius
from ...common.polling import SINGLE_ACTIVE_MESH, ctx_active_object, poll_with_message
from ..core.base_modal_operator import BaseModalOperator, register_modal_operator, unregister_modal_operator
from ...common.planes import (
    Plane, offset_plane, plane_from_edge, plane_from_face, plane_from_three_vertices, plane_from_vertex, plane_rotation,
    rotate_plane,
)


REQUIRED_VERTS = 3


class VIEW3D_OT_relay_sketch_surface(BaseModalOperator):
    bl_idname = "view3d.relay_sketch_surface"
    bl_label = "Sketch Surface"
    bl_description = describe("Align the view and the 3D cursor to a surface picked from the active mesh")

    CURSOR_PICKING = True
    VIEWPORT_DRAWING = True

    view_align: bpy.props.BoolProperty(name="View Align", default=True)

    overlay_properties = {
        "pick": Static("Selection", "Nothing", description="Select a face, an edge, or up to three vertices"),
        "offset": Numeric(
            "Offset", 0.0,
            step=0.1, fine_step=0.01, unit="LENGTH",
            description="Slide the plane along its normal",
        ),
        "angle": Numeric(
            "Angle", 0.0,
            step=radians(15.0), fine_step=radians(1.0), min=radians(-180.0), max=radians(180.0),
            wrap=True, unit="ANGLE",
            description="Pivot the plane around the picked edge",
            visible_when=lambda values: values["pick"] == "Edge",
        ),
        "view_align": Toggle("View Align", True, description="Face the view directly at the plane on confirm"),
        "set_cursor": Toggle("Set 3D Cursor", True, description="Set the 3D cursor at the plane on confirm"),
        "orthographic": Toggle(
            "Orthographic", True,
            description="Switch the view to orthographic on confirm",
            visible_when=lambda values: values["view_align"],
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = ("angle", "offset")

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.view_align:
            return cls.bl_description

        return describe("Set the 3D cursor on a surface picked from the active mesh")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_ACTIVE_MESH)

    def _on_invoke(self, context: Context) -> None:
        self.pick_kind = "NONE"
        self.picked_element: Optional[Union[BMFace, BMEdge]] = None
        self.picked_verts: list[BMVert] = []
        self.plane: Optional[Plane] = None

        self._set_property_default("view_align", self.view_align)

        self._init_picking(context, ctx_active_object(context))

    def _update_pick_property(self) -> None:
        if self.pick_kind == "VERTS":
            label = f"Vertices {len(self.picked_verts)}/{REQUIRED_VERTS}"
        else:
            label = picking_config.ELEMENT_LABELS.get(
                self.pick_kind, picking_config.NOTHING_PICKED_LABEL)

        self.set_resolved_value("pick", label)

    def _on_pick(self, context: Context, event: Event) -> None:
        hit = self._pick_at(event)

        if hit is None:
            return

        kind, element = hit

        if kind == "VERT":
            if self.pick_kind != "VERTS":
                self.pick_kind = "VERTS"
                self.picked_element = None
                self.picked_verts = []

            if element in self.picked_verts:
                self.picked_verts.remove(element)
            elif len(self.picked_verts) < REQUIRED_VERTS:
                self.picked_verts.append(element)
        else:
            self.pick_kind = kind
            self.picked_element = element
            self.picked_verts = []

        self._update_pick_property()

    def _on_undo(self, context: Context) -> None:
        if self.picked_verts:
            self.picked_verts.pop()

        if not self.picked_verts:
            self.pick_kind = "NONE"
            self.picked_element = None

        self._update_pick_property()

    def _on_mouse_move(self, context: Context, event: Event) -> bool:
        return self._update_hover(event)

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        self.plane = self._resolve_plane()

    def _base_plane(self) -> Optional[Plane]:
        if self.pick_kind == "FACE":
            assert isinstance(self.picked_element, BMFace)

            return plane_from_face(self.pick_object, self.picked_element)

        if self.pick_kind == "EDGE":
            assert isinstance(self.picked_element, BMEdge)

            return plane_from_edge(self.pick_object, self.picked_element)

        if self.pick_kind == "VERTS" and len(self.picked_verts) == 1:
            return plane_from_vertex(self.pick_object, self.picked_verts[0])

        if self.pick_kind == "VERTS" and len(self.picked_verts) == REQUIRED_VERTS:
            return plane_from_three_vertices(self.pick_object, self.picked_verts, self._view_direction())

        return None

    def _resolve_plane(self) -> Optional[Plane]:
        plane = self._base_plane()

        if plane is None:
            return None

        if self.pick_kind == "EDGE":
            plane = rotate_plane(plane, plane.tangent, self._get_property_value("angle"))

        return offset_plane(plane, self._get_property_value("offset"))

    def _view_direction(self) -> Vector:
        return self.navigation_region_3d.view_rotation @ Vector((0.0, 0.0, 1.0))

    def _finish(self, context: Context) -> OperatorResult:
        if self.plane is None:
            self.report({"WARNING"}, "Pick a face, an edge, or one or three vertices first")

            return {"RUNNING_MODAL"}

        return super()._finish(context)

    def _on_finish(self, context: Context) -> None:
        assert self.plane is not None

        view_rotation = plane_rotation(self.plane)
        view_origin = self.plane.origin

        if self._get_property_value("view_align"):
            region_3d = self.navigation_region_3d
            region_3d.view_rotation = view_rotation
            region_3d.view_location = view_origin

            if self._get_property_value("orthographic"):
                region_3d.view_perspective = "ORTHO"

        if self._get_property_value("set_cursor"):
            assert context.scene is not None
            cursor = context.scene.cursor
            cursor.location = view_origin
            cursor.rotation_mode = "QUATERNION"
            cursor.rotation_quaternion = view_rotation

    def _draw_viewport_content(self) -> None:
        self._draw_pick_highlights()
        self._draw_hover_highlight()
        self._draw_plane()

    def _draw_pick_highlights(self) -> None:
        if self.pick_kind in ("FACE", "EDGE"):
            assert self.picked_element is not None
            self._draw_highlight(self.pick_kind, self.picked_element)

            return

        for vert in self.picked_verts:
            self._draw_highlight("VERT", vert)

    def _draw_highlight(self, kind: str, element: Any) -> None:
        draw_element_highlight(self.pick_object, kind, element, 1.0, self.draw_scale, self.navigation_region)

    def _draw_plane(self) -> None:
        if self.plane is None:
            return

        radius = indicator_radius(self.navigation_region_3d, self._picked_radius())

        draw_plane_indicator(self.plane, radius, self.draw_scale, self.navigation_region)

    def _picked_radius(self) -> float:
        if self.pick_kind in ("FACE", "EDGE"):
            assert self.picked_element is not None

            return self.element_radius(self.pick_kind, self.picked_element)

        if len(self.picked_verts) == REQUIRED_VERTS:
            matrix = self.pick_object.matrix_world
            coords = [matrix @ vert.co for vert in self.picked_verts]
            center = sum(coords, Vector()) / REQUIRED_VERTS

            return max((coord - center).length for coord in coords)

        return 0.0


def register() -> None:
    register_modal_operator(VIEW3D_OT_relay_sketch_surface)


def unregister() -> None:
    unregister_modal_operator(VIEW3D_OT_relay_sketch_surface)
