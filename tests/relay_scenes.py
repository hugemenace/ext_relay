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


import bpy
import bmesh
import blender_scenes as scenes

from typing import Any
from collections.abc import Sequence
from bpy.types import Curve, Object, Lattice


Vector3 = tuple[float, float, float]

STEP_UP = "WHEELUPMOUSE"
NEXT = "TAB"
FINISH = "RET"
CANCEL = "ESC"

# The kinds of edit mesh layer that hold generic attributes. UV maps and vertex groups have layers of their own.
EDIT_LAYER_KINDS = ("float", "int", "bool", "float_vector", "float_color", "color", "string")

# A modifier's fields that hold Blender data, or that Blender only uses internally, are left out of the fingerprint.
SKIPPED_FIELDS = {"rna_type", "name", "type", "is_override_data", "persistent_uid", "execution_time", "debug_options"}


# `scenes.clear_scene` removes the objects but leaves their data, so the data is purged
# too. Every scene then names its objects and data the same, however many came before it.
def fresh_scene() -> None:
    scenes.clear_scene()
    # The stubs declare no arguments, but Blender takes `do_recursive`.
    bpy.data.orphans_purge(do_recursive=True)  # pyright: ignore[reportCallIssue]


def mesh_object(
    name: str, vertices: Sequence[Vector3], faces: Sequence[Sequence[int]], edges: Sequence[Sequence[int]] = (),
) -> Object:
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(list(vertices), [list(edge) for edge in edges], [list(face) for face in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scenes.CONTEXT.scene.collection.objects.link(obj)

    return obj


# Each cuboid adds 8 vertices and 6 faces: the bottom, top, front, right, back and left, in that order.
def cuboid(name: str, low: Vector3, high: Vector3) -> Object:
    (x0, y0, z0), (x1, y1, z1) = low, high
    vertices = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)]

    return mesh_object(name, vertices, faces)


def cube(name: str, size: float = 2.0, centre: Vector3 = (0.0, 0.0, 0.0)) -> Object:
    half = size / 2
    low = (centre[0] - half, centre[1] - half, centre[2] - half)
    high = (centre[0] + half, centre[1] + half, centre[2] + half)

    return cuboid(name, low, high)


def curve(name: str, points: Sequence[Vector3]) -> Object:
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)

    for point, location in zip(spline.points, points, strict=True):
        point.co = (*location, 1.0)

    obj = bpy.data.objects.new(name, data)
    scenes.CONTEXT.scene.collection.objects.link(obj)

    return obj


# In edit mode, the select mode is set to `domain` and only the given elements are selected. Edges are vertex pairs.
def select(obj: Object, domain: str, elements: Sequence[Any]) -> None:
    scenes.CONTEXT.tool_settings.mesh_select_mode = [domain == name for name in ("VERTEX", "EDGE", "FACE")]
    bm = bmesh.from_edit_mesh(scenes.mesh_of(obj))
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    for sequence in (bm.verts, bm.edges, bm.faces):
        for item in sequence:
            item.select = False

    for element in elements:
        if domain == "EDGE":
            wanted = set(element)
            item = next(edge for edge in bm.edges if {vert.index for vert in edge.verts} == wanted)
        else:
            item = (bm.verts if domain == "VERTEX" else bm.faces)[element]

        item.select_set(True)
        bm.select_history.add(item)

    bmesh.update_edit_mesh(scenes.mesh_of(obj), loop_triangles=False)


# The mouse is at the middle of the 3D Viewport's region unless a position is given.
def event(
    kind: str,
    value: str = "PRESS",
    position: tuple[int, int] | None = None,
    shift: bool = False,
    ctrl: bool = False,
    alt: bool = False,
) -> scenes.Event:
    region = scenes.CONTEXT.region
    position = position or (region.width // 2, region.height // 2)

    return scenes.Event(kind, value, position, shift=shift, ctrl=ctrl, alt=alt)


# The tool is invoked with the mouse at `at`, or at the middle of the region, and each key is then
# pressed there in turn. A key given as a tuple is passed to `event` as its arguments instead.
def drive(
    idname: str, keys: Sequence[Any] = (), at: Vector3 | None = None, draw: bool = True, **properties: Any,
) -> scenes.ModalRun:
    with scenes.view_3d():
        position = scenes.region_position(at) if at is not None else None
        events = [event("NONE", "NOTHING", position)]
        events += [event(*key) if isinstance(key, tuple) else event(key, position=position) for key in keys]

        return scenes.drive_events(scenes.operator_classes()[idname], events, draw=draw, **properties)


# Each step's drawing is reduced to the text it drew, and the drawing errors of every step are collected.
def outcome(run: scenes.ModalRun) -> dict[str, Any]:
    errors = [handler for step in run.drawn for handler in step if isinstance(handler, str)]
    text = [
        [call[1][1] for handler in step if isinstance(handler, list) for call in handler if call[0] == "blf.draw"]
        for step in run.drawn
    ]

    return {
        "results": run.results,
        "reports": run.reports,
        "draw errors": errors,
        "handlers left": run.handlers_left,
        "text": text,
    }


# Everything a tool can change in the scene: the objects with their placement, display and modifiers, the mesh
# data, and Blender's data-blocks. A cancelled tool must leave the same fingerprint as before it was invoked.
def fingerprint() -> dict[str, Any]:
    objects = {obj.name: _object_fingerprint(obj) for obj in bpy.data.objects}
    blocks = {
        kind: sorted(block.name for block in getattr(bpy.data, kind))
        for kind in ("meshes", "curves", "lattices", "materials", "node_groups", "lights", "collections")
    }

    return {"objects": objects, "data": blocks, "active": _active_name(), "mode": scenes.CONTEXT.mode}


def _active_name() -> str | None:
    active = scenes.CONTEXT.view_layer.objects.active

    return active.name if active is not None else None


def _object_fingerprint(obj: Object) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "type": obj.type,
        "data": obj.data.name if obj.data is not None else None,
        "matrix": _rounded([row[:] for row in obj.matrix_world]),
        "parent": obj.parent.name if obj.parent is not None else None,
        "display": [obj.display_type, obj.hide_render, obj.hide_get(), obj.visible_camera],
        "selected": obj.select_get(),
        "modifiers": [_modifier_fingerprint(modifier) for modifier in obj.modifiers],
        "materials": [slot.material.name if slot.material is not None else None for slot in obj.material_slots],
    }

    if obj.type == "MESH":
        entry["mesh"] = _mesh_fingerprint(obj)

    if isinstance(obj.data, Lattice):
        lattice = obj.data
        resolution = [lattice.points_u, lattice.points_v, lattice.points_w]
        interpolation = [lattice.interpolation_type_u, lattice.interpolation_type_v, lattice.interpolation_type_w]
        entry["lattice"] = [resolution, interpolation, lattice.use_outside]

    if isinstance(obj.data, Curve):
        entry["curve"] = [_rounded([point.co[:] for point in spline.points]) for spline in obj.data.splines]

    return entry


def _modifier_fingerprint(modifier: Any) -> dict[str, Any]:
    fields = {
        prop.identifier: _plain(getattr(modifier, prop.identifier))
        for prop in modifier.bl_rna.properties
        if prop.identifier not in SKIPPED_FIELDS and prop.type != "COLLECTION"
    }

    if modifier.type == "NODES" and modifier.node_group is not None:
        node_groups = scenes.addon("common.node_groups")
        inputs = [
            item.identifier
            for item in modifier.node_group.interface.items_tree
            if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.socket_type != "NodeSocketGeometry"
        ]
        fields["inputs"] = {
            identifier: _plain(node_groups.get_node_input(modifier, identifier)) for identifier in inputs
        }

    return {"name": modifier.name, "type": modifier.type, "fields": fields}


# In edit mode, the edit mesh is copied to the mesh first, so its changes are read without leaving edit mode.
def _mesh_fingerprint(obj: Object) -> dict[str, Any]:
    if obj.mode == "EDIT":
        obj.update_from_editmode()

    mesh = scenes.mesh_of(obj)

    return {
        "counts": [len(mesh.vertices), len(mesh.edges), len(mesh.polygons)],
        "vertices": _rounded([vert.co[:] for vert in mesh.vertices]),
        "attributes": _edit_attributes(obj) if obj.mode == "EDIT" else _attributes(obj),
        "vertex groups": [group.name for group in obj.vertex_groups],
    }


def _attributes(obj: Object) -> list[Any]:
    return sorted(
        [attribute.name, attribute.domain, _attribute_values(attribute)]
        for attribute in scenes.mesh_of(obj).attributes
        if not attribute.name.startswith(".")
    )


# In edit mode, the mesh's attributes hold no values, so they are read from the edit mesh's layers instead.
def _edit_attributes(obj: Object) -> list[Any]:
    bm = bmesh.from_edit_mesh(scenes.mesh_of(obj))
    loops = [loop for face in bm.faces for loop in face.loops]
    domains = (
        ("POINT", bm.verts, list(bm.verts)), ("EDGE", bm.edges, list(bm.edges)), ("FACE", bm.faces, list(bm.faces)),
    )
    attributes = []

    for domain, sequence, elements in (*domains, ("CORNER", bm.loops, loops)):
        for kind in EDIT_LAYER_KINDS:
            for name, layer in getattr(sequence.layers, kind, {}).items():
                if not name.startswith("."):
                    attributes.append([name, domain, [_plain(element[layer]) for element in elements]])

    return sorted(attributes)


# The stubs declare `data` only on each type's own attribute class, such as `FloatAttribute`, not on `Attribute`.
def _attribute_values(attribute: Any) -> list[Any]:
    return [_attribute_value(item) for item in attribute.data]


# Each attribute type keeps its value in a field of its own name.
def _attribute_value(item: Any) -> Any:
    for field in ("value", "vector", "color"):
        if hasattr(item, field):
            return _plain(getattr(item, field))

    return None


def _plain(value: Any) -> Any:
    if isinstance(value, bpy.types.ID):
        return value.name

    if isinstance(value, (bool, int, str)) or value is None:
        return value

    if isinstance(value, float):
        return round(value, 4)

    if isinstance(value, (set, frozenset)):
        return sorted(value)

    if hasattr(value, "__len__") and hasattr(value, "__getitem__"):
        return [_plain(item) for item in value]

    return type(value).__name__


def _rounded(rows: Any) -> Any:
    return [[round(value, 4) + 0.0 for value in row] for row in rows]
