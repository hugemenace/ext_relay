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


from typing import Any
from pathlib import Path
from tooling.lib.blender_session import Session, run


PRELUDE = """
import bpy
scene = relay_scenes
results = {}

def boxes(*names):
    scene.fresh_scene()
    made = [scene.cube(name) for name in names]
    scenes.make_active(made)

    return made

def call(idname, **properties):
    with scenes.view_3d():
        return scenes.call(idname, **properties)

# The keys are held as the operator is invoked, and the properties are set before it.
def invoke(idname, keys=(), **properties):
    held = {key: True for key in keys}

    with scenes.view_3d():
        events = [scene.event("NONE", "NOTHING", **held)]
        run = scenes.drive_events(scenes.operator_classes()[idname], events, **properties)

    return [run.results[-1], [report[1] for report in run.reports]]

def modifiers(obj):
    return [modifier.type for modifier in obj.modifiers]

# The other object becomes a util of the first through a boolean, which Relay's own tool adds.
def with_util():
    box, cutter = boxes("Box", "Cutter")
    scenes.make_active([box, cutter])
    scene.drive("object.relay_boolean_standard", [scene.FINISH])
    scenes.make_active([cutter])

    return box, cutter

def util_state(obj):
    return [obj.display_type, obj.hide_render, obj.hide_get()]
"""


def run_script(blender: Session, tmp_path: Path, body: str) -> tuple[dict[str, Any], list[str]]:
    outcome = run(blender, PRELUDE + body + '\nscenes.record("results", results)\n', tmp_path)

    return outcome.results["results"], outcome.errors


def test_the_boolean_util_operators_change_every_boolean_that_uses_the_util(blender: Session, tmp_path: Path) -> None:
    body = """
box, cutter = with_util()
results["util"] = util_state(cutter)
call("object.relay_duplicate_boolean_utility")
duplicate = scenes.CONTEXT.active_object
results["duplicated"] = [
    [modifier.object.name for modifier in box.modifiers], duplicate.name, util_state(duplicate), duplicate.select_get(),
]

box, cutter = with_util()
call("object.relay_disconnect_boolean_utility")
results["disconnected"] = [modifiers(box), util_state(cutter), cutter.parent]

box, cutter = with_util()
invoke("object.relay_disconnect_boolean_utility", ["shift"])
copy = scenes.CONTEXT.selected_objects[0]
results["disconnected a duplicate"] = [modifiers(box), util_state(cutter), copy.name, util_state(copy)]

box, cutter = with_util()
call("object.relay_remove_boolean_utility")
results["removed"] = [modifiers(box), sorted(obj.name for obj in bpy.data.objects)]
"""
    results, errors = run_script(blender, tmp_path, body)

    assert errors == []
    assert results == {
        "util": ["WIRE", True, False],
        "duplicated": [["Cutter", "Cutter.001"], "Cutter.001", ["WIRE", True, False], True],
        "disconnected": [[], ["SOLID", False, False], None],
        "disconnected a duplicate": [["BOOLEAN"], ["WIRE", True, False], "Cutter.001", ["SOLID", False, False]],
        "removed": [[], ["Box"]],
    }


def test_the_data_operators_mark_clear_and_delete_mesh_data(blender: Session, tmp_path: Path) -> None:
    body = """
import bmesh
box, = boxes("Box")
scenes.edit([box])

def marks():
    box.update_from_editmode()
    mesh = box.data

    return [sum(edge.use_seam for edge in mesh.edges), sum(edge.use_edge_sharp for edge in mesh.edges)]

scene.select(box, "EDGE", [(0, 1), (0, 2)])
results["marked"] = [call("mesh.relay_mark_sharp_and_seam"), marks()]
results["cleared"] = [call("mesh.relay_clear_edge_marks"), marks()]
results["nothing to clear"] = call("mesh.relay_clear_edge_marks")

box.vertex_groups.new(name="First")
box.vertex_groups.new(name="Second")
results["deleted groups"] = [call("mesh.relay_delete_all_vertex_groups"), len(box.vertex_groups)]
results["no groups"] = call("mesh.relay_delete_all_vertex_groups")

bm = bmesh.from_edit_mesh(box.data)
bm.verts.layers.float.new("Point")
bm.faces.layers.int.new("Face")
bmesh.update_edit_mesh(box.data)
attributes = lambda: scene.fingerprint()["objects"]["Box"]["mesh"]["attributes"]
results["deleted face attributes"] = [call("mesh.relay_delete_all_attributes", domain="FACE"), attributes()]
results["deleted attributes"] = [call("mesh.relay_delete_all_attributes"), attributes()]
results["no attributes"] = call("mesh.relay_delete_all_attributes")

bm = bmesh.from_edit_mesh(box.data)
bm.verts.layers.float.new("Point")
bmesh.update_edit_mesh(box.data)
results["delete without Ctrl"] = invoke("mesh.relay_delete_attribute", attribute_name="Point")
results["delete with Ctrl"] = invoke("mesh.relay_delete_attribute", ["ctrl"], attribute_name="Point")
scenes.leave_edit()
"""
    results, errors = run_script(blender, tmp_path, body)

    assert results["marked"] == [["FINISHED"], [2, 2]]
    assert results["cleared"] == [["FINISHED"], [0, 0]]
    assert results["nothing to clear"] == ["CANCELLED"]
    assert results["deleted groups"] == [["FINISHED"], 0]
    assert results["deleted face attributes"][0] == ["FINISHED"]
    assert [entry[:2] for entry in results["deleted face attributes"][1]] == [["Point", "POINT"]]
    assert results["deleted attributes"] == [["FINISHED"], []]
    assert results["delete without Ctrl"] == [["CANCELLED"], ["This attribute can't be recalled (hold Ctrl to delete)"]]
    assert results["delete with Ctrl"] == [["FINISHED"], ["Deleted the attribute: Point"]]
    assert errors == []


def test_the_peripheral_operators_set_materials_names_and_stacks(blender: Session, tmp_path: Path) -> None:
    body = """
box, other = boxes("Box", "Other")
results["assigned"] = [call("object.relay_assign_id_material"), [slot.material.name for slot in box.material_slots]]
results["cleared"] = [call("object.relay_clear_all_materials"), len(box.material_slots), len(other.material_slots)]
results["nothing to clear"] = call("object.relay_clear_all_materials")

scenes.make_active([box])
scenes.edit([box])
scene.select(box, "FACE", [1])
results["faces without a slot"] = call("object.relay_assign_id_material")
scenes.leave_edit()
call("object.relay_assign_id_material")
scenes.edit([box])
scene.select(box, "FACE", [1])
colors = scenes.operator("object.relay_assign_id_material").get_rna_type().properties["color"].enum_items
results["faces"] = call("object.relay_assign_id_material", color=colors[1].identifier)
scenes.leave_edit()
results["face materials"] = [len(box.material_slots), [face.material_index for face in box.data.polygons]]

box, other = boxes("Box", "Other")
box.data.name = "Shared"
results["name sync"] = [call("object.relay_name_sync"), box.data.name, other.data.name]
results["nothing to sync"] = call("object.relay_name_sync")

# Linked data cannot be renamed, so Name Sync leaves it alone and still renames the local data.
import os, tempfile
box, = boxes("Box")
box.data.name = "Local"
library = os.path.join(tempfile.mkdtemp(), "library.blend")
bpy.data.libraries.write(library, {bpy.data.meshes.new("Linked")})
bpy.data.meshes.remove(bpy.data.meshes["Linked"])
with bpy.data.libraries.load(library, link=True) as (source, target):
    target.meshes = ["Linked"]
holder = bpy.data.objects.new("Holder", bpy.data.meshes["Linked", library])
scenes.CONTEXT.scene.collection.objects.link(holder)
scenes.make_active([box, holder])
results["linked data"] = [call("object.relay_name_sync"), box.data.name, holder.data.name]
scenes.make_active([holder])
results["only linked data"] = call("object.relay_name_sync")

box, = boxes("Box.001")
results["high"] = [call("object.relay_set_lod_suffix"), box.name, box.data.name]
results["low"] = [call("object.relay_set_lod_suffix", lod="LOW"), box.name, box.data.name]

box, = boxes("Box")
results["remesh stack"] = [call("object.relay_remesh_stack"), modifiers(box)]
results["remesh stack again"] = call("object.relay_remesh_stack")
results["triangulate"] = [call("object.relay_triangulate"), modifiers(box)]
results["triangulate again"] = call("object.relay_triangulate")
results["weighted normals"] = [call("object.relay_weighted_normals"), modifiers(box)]
results["weighted normals again"] = call("object.relay_weighted_normals")
other = scene.cube("Other", centre=(4, 0, 0))
scenes.make_active([box, other])
results["weighted normals on the other"] = [call("object.relay_weighted_normals"), modifiers(box), modifiers(other)]
"""
    results, errors = run_script(blender, tmp_path, body)

    assert results["assigned"][0] == ["FINISHED"] and len(results["assigned"][1]) == 1
    assert results["cleared"] == [["FINISHED"], 0, 0]
    assert results["nothing to clear"] == ["CANCELLED"]
    assert results["faces without a slot"] == ["ERROR_REPORTED"]
    assert results["faces"] == ["FINISHED"]
    assert results["face materials"] == [2, [0, 1, 0, 0, 0, 0]]
    assert results["name sync"] == [["FINISHED"], "Box", "Other"]
    assert results["nothing to sync"] == ["CANCELLED"]
    assert results["linked data"] == [["FINISHED"], "Box", "Linked"]
    assert results["only linked data"] == ["CANCELLED"]
    assert results["high"] == [["FINISHED"], "Box_high", "Box_high"]
    assert results["low"] == [["FINISHED"], "Box_low", "Box_low"]
    assert results["remesh stack"] == [["FINISHED"], ["SUBSURF", "REMESH", "CORRECTIVE_SMOOTH"]]
    assert results["remesh stack again"] == ["CANCELLED"]
    assert results["triangulate"][1][-1] == "TRIANGULATE"
    assert results["triangulate again"] == ["CANCELLED"]
    assert results["weighted normals"][1][-2:] == ["WEIGHTED_NORMAL", "TRIANGULATE"]
    assert results["weighted normals again"] == ["CANCELLED"]
    assert results["weighted normals on the other"][0] == ["FINISHED"]
    assert results["weighted normals on the other"][1] == results["weighted normals"][1]
    assert results["weighted normals on the other"][2] == ["WEIGHTED_NORMAL"]
    assert errors == ["Error: Assign an object-wide material before assigning one to faces"]


def test_the_scene_operators_toggle_and_collect_utils_and_the_viewport(blender: Session, tmp_path: Path) -> None:
    body = """
box, cutter = with_util()
cutter.hide_set(True)
scenes.make_active([box])
box.select_set(False)
selected = lambda: [obj.name for obj in scenes.CONTEXT.selected_objects]
results["captured"] = [call("object.relay_capture_utils"), cutter.hide_get(), selected()]
bpy.ops.object.select_all(action="DESELECT")
results["hidden"] = [call("object.relay_toggle_utils"), cutter.hide_get()]
results["shown"] = [call("object.relay_toggle_utils"), cutter.hide_get()]

lone = scene.cube("Lone")
lone.display_type = "WIRE"
lone.hide_render = True
results["isolated"] = [call("object.relay_remove_isolated_utils"), sorted(obj.name for obj in bpy.data.objects)]

with scenes.view_3d():
    space = scenes.CONTEXT.space_data
    toggles = {
        "view3d.relay_toggle_overlays": lambda: space.overlay.show_overlays,
        "view3d.relay_toggle_face_orientation": lambda: space.overlay.show_face_orientation,
        "view3d.relay_toggle_wireframes": lambda: space.overlay.show_wireframes,
        "view3d.relay_toggle_cavity": lambda: space.shading.show_cavity,
    }
    for idname, read in toggles.items():
        before = read()
        scenes.call(idname)
        once = read()
        scenes.call(idname)
        results[idname] = [once != before, read() == before]

    shading = lambda: [space.shading.type, space.shading.light, space.shading.color_type]
    before = shading()
    scenes.call("view3d.relay_toggle_silhouette")
    silhouetted = shading()
    scenes.call("view3d.relay_toggle_silhouette")
    results["silhouette"] = [silhouetted != before, shading() == before]

    scenes.CONTEXT.scene.cursor.location = (1.0, 2.0, 3.0)
    scenes.call("view3d.relay_view_to_cursor")
    region_3d = space.region_3d
    results["view to cursor"] = [region_3d.view_perspective, [round(value, 3) for value in region_3d.view_location]]
"""
    results, errors = run_script(blender, tmp_path, body)

    assert errors == []
    assert results["captured"] == [["FINISHED"], False, ["Cutter"]]
    assert results["hidden"] == [["FINISHED"], True]
    assert results["shown"] == [["FINISHED"], False]
    assert results["isolated"] == [["FINISHED"], ["Box", "Cutter"]]

    for idname in ("overlays", "face_orientation", "wireframes", "cavity"):
        assert results[f"view3d.relay_toggle_{idname}"] == [True, True], idname

    assert results["silhouette"] == [True, True]
    assert results["view to cursor"] == ["ORTHO", [1.0, 2.0, 3.0]]


# A soft apply keeps Relay's Smooth by Angle, found by its tag, and applies a
# user's own node group, even one with a name that contains "Smooth By Angle".
def test_a_soft_apply_keeps_only_a_real_smooth_by_angle_modifier(blender: Session, tmp_path: Path) -> None:
    body = """
box, = boxes("Box")
scene.drive("object.relay_smooth_by_angle", [scene.FINISH])
group = bpy.data.node_groups.new("Smooth By Angle Custom", "GeometryNodeTree")
group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
group.links.new(group.nodes.new("NodeGroupInput").outputs[0], group.nodes.new("NodeGroupOutput").inputs[0])
box.modifiers.new("Custom", "NODES").node_group = group
results["before"] = len(box.modifiers)
results["applied"] = call("object.relay_apply_all_modifiers")
results["kept"] = [modifier.node_group.name == group.name for modifier in box.modifiers]
"""
    results, errors = run_script(blender, tmp_path, body)

    assert errors == []
    assert results == {"before": 2, "applied": ["FINISHED"], "kept": [False]}


def test_the_stack_and_origin_operators_change_the_selected_objects(blender: Session, tmp_path: Path) -> None:
    body = """
def stacked():
    box, = boxes("Box")
    box.modifiers.new("Bevel", "BEVEL")
    box.modifiers.new("Subdivision", "SUBSURF")

    return box

box = stacked()
results["applied"] = [call("object.relay_apply_all_modifiers"), modifiers(box), len(box.data.vertices) > 8]
box = stacked()
results["applied hard"] = [invoke("object.relay_apply_all_modifiers", ["shift"])[0], modifiers(box)]
box = stacked()
shown = lambda: [modifier.show_viewport for modifier in box.modifiers]
results["hidden"] = [call("object.relay_toggle_viewport_visibility"), shown()]
results["shown"] = [call("object.relay_toggle_viewport_visibility"), shown()]
results["delete without Ctrl"] = invoke("object.relay_delete_modifier", modifier_name="Bevel")
results["delete with Ctrl"] = [invoke("object.relay_delete_modifier", ["ctrl"], modifier_name="Bevel"), modifiers(box)]
results["deleted all"] = [call("object.relay_delete_all_modifiers"), modifiers(box)]

box, = boxes("Box")
for vert in box.data.vertices:
    vert.co.x += 4.0
location = lambda: [round(value, 3) for value in box.location]
results["origin"] = [call("object.relay_set_origin"), location(), round(box.data.vertices[0].co.x, 3)]
scenes.CONTEXT.scene.cursor.location = (0.0, 0.0, 5.0)
results["origin at the cursor"] = [invoke("object.relay_set_origin", ["alt"])[0], location()]
scenes.edit([box])
scene.select(box, "VERTEX", [0])
results["origin at the selection"] = [call("object.relay_set_origin"), location()]
scenes.leave_edit()
"""
    results, errors = run_script(blender, tmp_path, body)

    assert errors == []
    assert results["applied"] == [["FINISHED"], ["SUBSURF"], True]
    assert results["applied hard"] == [["FINISHED"], []]
    assert results["hidden"] == [["FINISHED"], [False, False]]
    assert results["shown"] == [["FINISHED"], [True, True]]
    assert results["delete without Ctrl"] == [["CANCELLED"], ["This modifier can't be recalled (hold Ctrl to delete)"]]
    assert results["delete with Ctrl"] == [[["FINISHED"], ["Deleted the modifier: Bevel"]], ["SUBSURF"]]
    assert results["deleted all"] == [["FINISHED"], []]
    assert results["origin"] == [["FINISHED"], [4.0, 0.0, 0.0], -1.0]
    assert results["origin at the cursor"] == [["FINISHED"], [0.0, 0.0, 5.0]]
    assert results["origin at the selection"] == [["FINISHED"], [3.0, -1.0, -1.0]]


def test_the_primitives_face_the_3d_cursor_or_the_view_with_alt(blender: Session, tmp_path: Path) -> None:
    body = """
from mathutils import Euler

scene.fresh_scene()
cursor = scenes.CONTEXT.scene.cursor
cursor.location = (1.0, 2.0, 3.0)
cursor.rotation_euler = Euler((0.5, 0.0, 0.0))

with scenes.view_3d():
    view = scenes.CONTEXT.space_data.region_3d.view_rotation.copy()

def created(idname, keys=()):
    result = invoke(idname, keys)[0]
    obj = scenes.CONTEXT.active_object
    rotation = obj.matrix_world.to_quaternion()
    state = [
        result,
        [round(value, 3) for value in obj.location],
        rotation.rotation_difference(cursor.matrix.to_quaternion()).angle < 1e-4,
        rotation.rotation_difference(view).angle < 1e-4,
        obj.mode,
        [vert.select for vert in obj.data.vertices] if obj.mode == "OBJECT" else None,
    ]
    if obj.mode == "EDIT":
        obj.update_from_editmode()
        state[-1] = [vert.select for vert in obj.data.vertices]
        scenes.leave_edit()

    return state

for name in ("plane", "cube", "vertex"):
    results[name] = created(f"object.relay_create_{name}")
    results[f"{name} with Alt"] = created(f"object.relay_create_{name}", ["alt"])
"""
    results, errors = run_script(blender, tmp_path, body)

    assert errors == []

    for name in ("plane", "cube", "vertex"):
        mode = "EDIT" if name == "vertex" else "OBJECT"
        assert results[name][:5] == [["FINISHED"], [1.0, 2.0, 3.0], True, False, mode], name
        assert results[f"{name} with Alt"][:5] == [["FINISHED"], [1.0, 2.0, 3.0], False, True, mode], name

    assert results["vertex"][5] == [True]
    assert results["vertex with Alt"][5] == [True]


# Background Blender cannot open a menu, so the module's `bpy` is replaced, and the call it makes is checked instead.
def test_the_menu_caller_opens_the_named_menu(blender: Session, tmp_path: Path) -> None:
    body = """
module = scenes.addon("common.menus")
calls = scenes.OperatorCalls()
module.bpy = calls
try:
    call("wm.relay_call_menu", name="RELAY_MT_main")
finally:
    module.bpy = bpy
results["calls"] = calls.calls
"""
    results, errors = run_script(blender, tmp_path, body)

    assert errors == []
    assert results["calls"] == [["wm.call_menu", []]]


# Each operator, run from a script in each scene where its poll passes, finishes or reports a message.
def test_no_operator_lets_an_exception_escape_when_run_from_a_script(blender: Session, tmp_path: Path) -> None:
    results, _errors = run_script(blender, tmp_path, 'results["escaped"] = scenes.sweep_operators()\n')

    assert results["escaped"] == []
