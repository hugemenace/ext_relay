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

from functools import partial
from typing import Any, NamedTuple, Optional
from collections.abc import Callable, Iterator

from ..icons import icon_value
from ...common.host import Icon
from ...common.attributes import active_domain
from ..config.id_materials import ID_MATERIALS


class Display(NamedTuple):
    label: str
    icon: Icon


# One operator can have several menu entries that differ only in the properties they set.
# Each row describes one menu button, and menus refer to rows by their key in `OPERATORS`.
class OperatorRow(NamedTuple):
    idname: str
    label: str
    icon: Icon
    properties: dict[str, Any]
    icon_loader: Optional[Callable[[], int]] = None
    display_loader: Optional[Callable[[], Display]] = None
    properties_loader: Optional[Callable[[], dict[str, Any]]] = None

    # A custom icon's ID is only assigned when its preview collection loads, after this table
    # is built, so a row stores a function that looks up the ID when the menu is drawn.
    def resolved_icon_value(self) -> int:
        return self.icon_loader() if self.icon_loader is not None else 0

    def resolved_display(self) -> Display:
        return self.display_loader() if self.display_loader is not None else Display(self.label, self.icon)

    def resolved_properties(self) -> dict[str, Any]:
        return self.properties_loader() if self.properties_loader is not None else self.properties


# A new attribute is created on the active select mode's domain,
# so the label and icon are chosen when the menu is drawn.
def attribute_display() -> Display:
    domain = active_domain()

    return Display(f"Create {domain.label} Attribute", domain.icon)


def delete_domain_attributes_display() -> Display:
    return Display(f"Delete {active_domain().label} Attributes", "TRASH")


def active_domain_properties() -> dict[str, Any]:
    return {"domain": active_domain().rna}


OPERATORS: dict[str, OperatorRow] = {
    "boolean_interactive": OperatorRow("object.relay_boolean_standard", "Interactive", "MOD_BOOLEAN", {}),
    "boolean_difference": OperatorRow(
        "object.relay_boolean_standard", "Difference", "SELECT_SUBTRACT", {"operation": "DIFFERENCE"}
    ),
    "boolean_union": OperatorRow("object.relay_boolean_standard", "Union", "SELECT_EXTEND", {"operation": "UNION"}),
    "boolean_intersect": OperatorRow(
        "object.relay_boolean_standard", "Intersect", "SELECT_INTERSECT", {"operation": "INTERSECT"}
    ),
    "duplicate_boolean_utility": OperatorRow(
        "object.relay_duplicate_boolean_utility", "Duplicate Utility", "CON_SIZELIKE", {}
    ),
    "disconnect_boolean_utility": OperatorRow(
        "object.relay_disconnect_boolean_utility", "Disconnect Utility", "UNLINKED", {}
    ),
    "remove_boolean_utility": OperatorRow("object.relay_remove_boolean_utility", "Remove Utility", "TRASH", {}),
    "edge_bevel": OperatorRow("object.relay_edge_bevel", "Edge Bevel", "MOD_BEVEL", {}),
    "vertex_bevel": OperatorRow("object.relay_vertex_bevel", "Vertex Bevel", "VERTEXSEL", {}),
    "smooth_by_angle": OperatorRow("object.relay_smooth_by_angle", "Smooth By Angle", "MOD_SMOOTH", {}),
    "weighted_normals": OperatorRow("object.relay_weighted_normals", "Weighted Normals", "MOD_NORMALEDIT", {}),
    "linear_array": OperatorRow("object.relay_linear_array", "Linear Array", "MOD_ARRAY", {}),
    "circular_array": OperatorRow("object.relay_circular_array", "Circular Array", "CURVE_NCIRCLE", {}),
    "mirror": OperatorRow("object.relay_mirror", "Mirror", "MOD_MIRROR", {}),
    "simple_deform": OperatorRow("object.relay_simple_deform", "Simple Deform", "MOD_SIMPLEDEFORM", {}),
    "lattice": OperatorRow("object.relay_lattice", "Lattice", "MOD_LATTICE", {}),
    "path_extrude": OperatorRow("object.relay_path_extrude", "Path Extrude", "ORIENTATION_NORMAL", {}),
    "revolve": OperatorRow("object.relay_revolve", "Revolve", "DRIVER_ROTATIONAL_DIFFERENCE", {}),
    "solidify": OperatorRow("object.relay_solidify", "Solidify", "MOD_SOLIDIFY", {}),
    "sweep": OperatorRow("object.relay_sweep", "Sweep", "MOD_CURVE", {}),
    "weld": OperatorRow("object.relay_weld", "Weld", "AUTOMERGE_ON", {}),
    "planar_decimate": OperatorRow("object.relay_planar_decimate", "Planar Decimate", "MOD_DECIM", {}),
    "create_vertex": OperatorRow("object.relay_create_vertex", "Create Vertex", "DOT", {}),
    "create_plane": OperatorRow("object.relay_create_plane", "Create Plane", "MESH_PLANE", {}),
    "create_cube": OperatorRow("object.relay_create_cube", "Create Cube", "MESH_CUBE", {}),
    "sketch_surface_view_align": OperatorRow(
        "view3d.relay_sketch_surface", "View Align", "VIEW_PERSPECTIVE", {"view_align": True}
    ),
    "sketch_surface_set_cursor": OperatorRow(
        "view3d.relay_sketch_surface", "Set 3D Cursor", "PIVOT_CURSOR", {"view_align": False}
    ),
    "view_to_cursor": OperatorRow("view3d.relay_view_to_cursor", "View to 3D Cursor", "ORIENTATION_CURSOR", {}),
    "draw_shape": OperatorRow("object.relay_draw_shape", "Draw Shape", "GREASEPENCIL", {}),
    "geometry_lift": OperatorRow("object.relay_geometry_lift", "Geometry Lift", "AREA_DOCK", {}),
    "path_smooth": OperatorRow("object.relay_path_smooth", "Path Smooth", "SMOOTHCURVE", {}),
    "set_origin": OperatorRow("object.relay_set_origin", "Set Origin", "OBJECT_ORIGIN", {}),
    "center_align": OperatorRow("object.relay_center_align", "Center Align", "SNAP_MIDPOINT", {}),
    "two_point_align": OperatorRow("object.relay_two_point_align", "Two Point Align", "DRIVER_DISTANCE", {}),
    "three_point_align": OperatorRow("object.relay_three_point_align", "Three Point Align", "MESH_DATA", {}),
    "create_mesh_attribute": OperatorRow(
        "mesh.relay_mesh_attribute", "Create Attribute", "MESH_DATA", {}, display_loader=attribute_display
    ),
    "delete_domain_attributes": OperatorRow(
        "mesh.relay_delete_all_attributes",
        "Delete Attributes",
        "TRASH",
        {},
        display_loader=delete_domain_attributes_display,
        properties_loader=active_domain_properties,
    ),
    "delete_all_attributes": OperatorRow(
        "mesh.relay_delete_all_attributes", "Delete All Attributes", "TRASH", {"domain": "ALL"}
    ),
    "create_vertex_group": OperatorRow("mesh.relay_vertex_group", "Create Vertex Group", "GROUP_VERTEX", {}),
    "delete_all_vertex_groups": OperatorRow("mesh.relay_delete_all_vertex_groups", "Delete Vertex Groups", "TRASH", {}),
    "set_vertex_distance": OperatorRow("mesh.relay_set_vertex_distance", "Set Vertex Distance", "CON_TRACKTO", {}),
    "set_edge_length": OperatorRow("mesh.relay_set_edge_length", "Set Edge Length", "DRIVER_DISTANCE", {}),
    "set_quad_size": OperatorRow("mesh.relay_set_quad_size", "Set Quad Size", "MOD_MESHDEFORM", {}),
    "mark_sharp_and_seam": OperatorRow("mesh.relay_mark_sharp_and_seam", "Mark Sharp & Seam", "UV_EDGESEL", {}),
    "remesh_stack": OperatorRow("object.relay_remesh_stack", "Remesh Stack", "OUTLINER_OB_META", {}),
    "triangulate": OperatorRow("object.relay_triangulate", "Triangulate", "MOD_TRIANGULATE", {}),
    "name_sync": OperatorRow("object.relay_name_sync", "Name Sync", "FILE_REFRESH", {}),
    "set_hp_suffix": OperatorRow("object.relay_set_lod_suffix", "Set HP Suffix", "ANTIALIASED", {"lod": "HIGH"}),
    "set_lp_suffix": OperatorRow("object.relay_set_lod_suffix", "Set LP Suffix", "ALIASED", {"lod": "LOW"}),
    "toggle_wireframes": OperatorRow("view3d.relay_toggle_wireframes", "Toggle Wireframes", "SHADING_WIRE", {}),
    "toggle_overlays": OperatorRow("view3d.relay_toggle_overlays", "Toggle Overlays", "OVERLAY", {}),
    "toggle_face_orientation": OperatorRow(
        "view3d.relay_toggle_face_orientation", "Toggle Face Orientation", "ORIENTATION_NORMAL", {}
    ),
    "toggle_cavity": OperatorRow("view3d.relay_toggle_cavity", "Toggle Cavity", "SHADING_RENDERED", {}),
    "toggle_silhouette": OperatorRow("view3d.relay_toggle_silhouette", "Toggle Silhouette", "MOD_MASK", {}),
    "toggle_utils": OperatorRow("object.relay_toggle_utils", "Toggle Utils", "OUTLINER_COLLECTION", {}),
    "capture_utils": OperatorRow("object.relay_capture_utils", "Capture Utils", "CON_OBJECTSOLVER", {}),
    "remove_isolated_utils": OperatorRow("object.relay_remove_isolated_utils", "Remove Isolated Utils", "TRASH", {}),
    "clear_all_materials": OperatorRow("object.relay_clear_all_materials", "Clear All Materials", "TRASH", {}),
    "create_light_rig": OperatorRow("object.relay_create_light_rig", "Lighting Rig", "LIGHT_AREA", {}),
}

# The ID material rows differ only by colour, so they are built
# from the palette in `config` instead of being listed here.
OPERATORS.update({
    f"id_material_{material.key.lower()}": OperatorRow(
        "object.relay_assign_id_material",
        material.label,
        "NONE",
        {"color": material.key},
        partial(icon_value, material.icon_name),
    )
    for material in ID_MATERIALS
})


def operator_item(item_id: str) -> OperatorRow:
    return OPERATORS[item_id]


def registered_operators() -> Iterator[OperatorRow]:
    yield from OPERATORS.values()


def operator_class(idname: str) -> Optional[type]:
    space, name = idname.split(".", 1)

    return getattr(bpy.types, f"{space.upper()}_OT_{name}", None)
