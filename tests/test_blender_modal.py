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
from tooling.lib.blender_session import Session, run, snapshot


SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"

# Each tool starts on the scene its setup builds. The setups put one mesh in object mode, two meshes
# with the second selected and the first active, or one mesh in edit mode with some elements selected.
PRELUDE = """
import bpy
from mathutils import Vector
scene = relay_scenes
results = {}

def one():
    scene.fresh_scene()
    box = scene.cube("Box")
    scenes.make_active([box])

    return box

def two():
    scene.fresh_scene()
    box = scene.cube("Box")
    other = scene.cube("Other", 0.5)
    other.location = (3.0, 0.0, 0.0)
    scenes.CONTEXT.view_layer.update()
    scenes.make_active([box, other])

    return box, other

def editing(domain, elements):
    def setup():
        box = one()
        scenes.edit([box])
        scene.select(box, domain, elements)

        return box

    return setup

def leave():
    if scenes.CONTEXT.object is not None and scenes.CONTEXT.object.mode != "OBJECT":
        scenes.leave_edit()

def at(location):
    with scenes.view_3d():
        return scenes.region_position(location)

def click(location):
    position = at(location)

    return [("MOUSEMOVE", "NOTHING", position), ("LEFTMOUSE", "PRESS", position)]

def modifier(obj, kind):
    return next(modifier for modifier in obj.modifiers if modifier.type == kind)

TOOLS = {
    "object.relay_edge_bevel": one,
    "object.relay_vertex_bevel": one,
    "object.relay_lattice": one,
    "object.relay_simple_deform": one,
    "object.relay_solidify": one,
    "object.relay_circular_array": one,
    "object.relay_linear_array": one,
    "object.relay_mirror": one,
    "object.relay_smooth_by_angle": one,
    "object.relay_planar_decimate": one,
    "object.relay_weld": one,
    "object.relay_path_extrude": one,
    "object.relay_revolve": one,
    "object.relay_path_smooth": one,
    "object.relay_boolean_standard": two,
    "object.relay_sweep": two,
    "mesh.relay_set_edge_length": editing("EDGE", [(0, 1)]),
    "mesh.relay_set_vertex_distance": editing("VERTEX", [0, 7]),
    "mesh.relay_set_quad_size": editing("FACE", [1]),
    "mesh.relay_mesh_attribute": editing("FACE", [1]),
    "mesh.relay_vertex_group": editing("VERTEX", [0, 1]),
}
"""

# The active setting is stepped up, then the next one is made active, round the overlay.
# Twelve rounds reach every setting of every tool, and some of them more than once.
SETTINGS_SCRIPT = (
    PRELUDE
    + """
STEPS = [scene.STEP_UP, scene.NEXT] * 12

def summary(run):
    outcome = scene.outcome(run)
    outcome["warnings"] = [report for report in outcome.pop("reports") if report[0] != ["INFO"]]
    outcome.pop("text")

    return outcome

for idname, setup in TOOLS.items():
    setup()
    before = scene.fingerprint()
    finished = summary(scene.drive(idname, STEPS + [scene.FINISH]))
    after = scene.fingerprint()
    leave()
    setup()
    before = scene.fingerprint()
    cancelled = summary(scene.drive(idname, STEPS + [scene.CANCEL]))
    results[idname] = {
        "finished": finished,
        "cancelled": cancelled,
        "restored": scene.fingerprint() == before,
        "after": after,
    }
    leave()

scenes.record("version", "{}.{}".format(*bpy.app.version))
scenes.record("results", results)
"""
)


def run_script(blender: Session, tmp_path: Path, script: str) -> dict[str, Any]:
    outcome = run(blender, script, tmp_path)

    assert outcome.errors == []

    return outcome.results


# A tool that raises while it runs is cancelled and reports nothing, so each step's result shows whether
# it raised. Each step also draws the overlay and the viewport indicators through the recorders.
def test_every_setting_of_every_tool_steps_finishes_and_cancels(blender: Session, tmp_path: Path) -> None:
    results = run_script(blender, tmp_path, SETTINGS_SCRIPT)
    steps = len(results["results"]["object.relay_mirror"]["finished"]["results"])
    running = [["RUNNING_MODAL"]] * (steps - 1)

    for idname, result in results["results"].items():
        finished, cancelled = result["finished"], result["cancelled"]

        assert finished["results"] == [*running, ["FINISHED"]], idname
        assert cancelled["results"] == [*running, ["CANCELLED"]], idname
        assert [finished["warnings"], cancelled["warnings"]] == [[], []], idname
        assert [finished["draw errors"], cancelled["draw errors"]] == [[], []], idname
        assert [finished["handlers left"], cancelled["handlers left"]] == [0, 0], idname
        assert result["restored"], idname

    # Modifier fields differ between Blender versions, so each version has its own snapshot.
    after = {idname: result["after"] for idname, result in results["results"].items()}

    assert after == snapshot(SNAPSHOTS / f"modal-{results['version']}.json", after)


VALUES_SCRIPT = (
    PRELUDE
    + """
box = one()
scene.drive("object.relay_mirror", [scene.FINISH])
results["mirror"] = list(modifier(box, "MIRROR").use_axis)
box = one()
scene.drive("object.relay_mirror", [scene.STEP_UP, scene.FINISH])
results["mirror stepped"] = list(modifier(box, "MIRROR").use_axis)

def bevel_width(keys):
    box = one()
    scene.drive("object.relay_edge_bevel", keys)

    return round(modifier(box, "BEVEL").width, 4)

results["bevel"] = bevel_width([scene.FINISH])
results["bevel stepped"] = bevel_width([scene.STEP_UP, scene.FINISH])
results["bevel fine step"] = bevel_width([(scene.STEP_UP, "PRESS", None, True), scene.FINISH])
results["bevel reset"] = bevel_width([scene.STEP_UP, scene.STEP_UP, "X", scene.FINISH])
results["bevel typed"] = bevel_width(["ZERO", "PERIOD", "TWO", "FIVE", scene.FINISH])

# Once a value is being typed, letters go into it instead of running shortcuts, so C does not toggle Clamp Overlap.
box = one()
scene.drive("object.relay_edge_bevel", ["FIVE", "C", scene.FINISH])
bevel = modifier(box, "BEVEL")
results["bevel typed with a letter"] = [round(bevel.width, 4), bevel.use_clamp_overlap]

settings = bpy.context.scene.unit_settings
settings.system = "IMPERIAL"
settings.length_unit = "INCHES"
results["bevel typed in millimetres"] = bevel_width(["FIVE", "M", "M", scene.FINISH])
inches = ("QUOTE", "PRESS", None, True)
results["bevel typed in feet and inches"] = bevel_width(["ONE", "QUOTE", "SIX", inches, scene.FINISH])
box = one()
text = scene.outcome(scene.drive("object.relay_edge_bevel", ["FIVE", "M", "M", scene.CANCEL]))["text"][3]
results["bevel typed in millimetres text"] = [line for line in text if line.startswith("Amount")]
settings.system = "METRIC"
settings.length_unit = "METERS"

# Shift has no effect on a typed value, so the active property's dot only shows a fine step between values.
def dots(keys):
    box = one()
    text = scene.outcome(scene.drive("object.relay_edge_bevel", keys + [scene.CANCEL]))["text"][len(keys)]

    return [glyph for glyph in ("●", "○") if glyph in text]

shift = ("LEFT_SHIFT", "PRESS", None, True)
results["dot with shift held"] = dots([shift])
results["dot with shift held while typing"] = dots(["FIVE", shift])

# Ctrl starts a drag from where the mouse is, and each pixel to the right adds the base sensitivity.
with scenes.view_3d():
    middle = scenes.CONTEXT.region.width // 2, scenes.CONTEXT.region.height // 2
right = middle[0] + 100, middle[1]
drag = [("MOUSEMOVE", "NOTHING", middle, False, True), ("MOUSEMOVE", "NOTHING", right, False, True)]
results["bevel dragged"] = bevel_width(drag + [scene.FINISH])
fine_drag = [("MOUSEMOVE", "NOTHING", middle, True, True), ("MOUSEMOVE", "NOTHING", right, True, True)]
results["bevel dragged finely"] = bevel_width(fine_drag + [scene.FINISH])
scenes.preferences().modal_mouse_base_sensitivity = 0.002
results["bevel dragged, double sensitivity"] = bevel_width(drag + [scene.FINISH])

box, other = two()
scene.drive("object.relay_boolean_standard", [scene.FINISH])
boolean = modifier(box, "BOOLEAN")
results["boolean"] = [boolean.operation, boolean.object.name, other.display_type, other.hide_render]
box, other = two()
scene.drive("object.relay_boolean_standard", [scene.CANCEL])
results["boolean cancelled"] = [len(box.modifiers), other.display_type, other.hide_render]

# A whole-number setting shows its value, steps and limits without decimals, and any other setting with two.
box = one()
text = scene.outcome(scene.drive("object.relay_edge_bevel", [scene.CANCEL]))["text"][0]
results["bevel text"] = [line for line in text if line.startswith(("Segments", "Amount"))]
results["bevel hints"] = [text[text.index(line) + 1] for line in results["bevel text"]]

box = one()
scene.drive("object.relay_lattice", [scene.FINISH])
lattice = modifier(box, "LATTICE").object
results["lattice"] = [lattice.type, lattice.name in scenes.CONTEXT.scene.objects]

box = one()
scenes.edit([box])
scene.select(box, "EDGE", [(0, 1)])
scene.drive("mesh.relay_set_edge_length", ["ONE", scene.FINISH])
box.update_from_editmode()
results["edge length"] = round((box.data.vertices[0].co - box.data.vertices[1].co).length, 4)
leave()

# While navigation is on, the wheel zooms instead of stepping a setting, and a middle mouse drag orbits.
box = one()
with scenes.view_3d():
    region_3d = scenes.CONTEXT.space_data.region_3d
    view = [region_3d.view_distance, region_3d.view_rotation.copy()]
orbit = [("MIDDLEMOUSE", "PRESS", middle), ("MOUSEMOVE", "NOTHING", (middle[0] + 50, middle[1] + 20))]
keys = ["ACCENT_GRAVE", scene.STEP_UP] + orbit + [("MIDDLEMOUSE", "RELEASE"), "ACCENT_GRAVE", scene.FINISH]
scene.drive("object.relay_edge_bevel", keys)
results["navigation"] = [
    round(modifier(box, "BEVEL").width, 4),
    region_3d.view_distance < view[0],
    region_3d.view_rotation != view[1],
]

# Escape cancels the tool while navigation is on.
box = one()
scene.drive("object.relay_edge_bevel", ["ACCENT_GRAVE", scene.CANCEL])
results["navigation cancelled"] = len(box.modifiers)
scenes.record("results", results)
"""
)


def test_keys_and_the_mouse_change_the_settings_they_should(blender: Session, tmp_path: Path) -> None:
    results = run_script(blender, tmp_path, VALUES_SCRIPT)["results"]

    assert results == {
        "mirror": [True, False, False],
        "mirror stepped": [False, True, False],
        "bevel": 0.1,
        "bevel stepped": 0.2,
        "bevel fine step": 0.15,
        "bevel reset": 0.1,
        "bevel typed": 0.25,
        "bevel typed with a letter": [5.0, True],
        "bevel typed in millimetres": 0.005,
        "bevel typed in feet and inches": 0.4572,
        "bevel typed in millimetres text": ['Amount: 0.2" (5mm|)'],
        "dot with shift held": ["○"],
        "dot with shift held while typing": ["●"],
        "bevel dragged": 0.2,
        "bevel dragged finely": 0.11,
        "bevel dragged, double sensitivity": 0.3,
        "boolean": ["DIFFERENCE", "Other", "WIRE", True],
        "boolean cancelled": [0, "TEXTURED", False],
        "bevel text": ["Amount: 0.10m", "Segments: 1"],
        "bevel hints": ["(Steps: ±0.10m / ±0.05m, Limit: 0.00m to ∞)", "(Steps: ±2 / ±1, Limit: 1 to ∞)"],
        "lattice": ["LATTICE", True],
        "edge length": 3.0,
        "navigation": [0.1, True, True],
        "navigation cancelled": 0,
    }


PICKING_SCRIPT = (
    PRELUDE
    + """
def picked(name, idname, keys):
    run = scene.drive(idname, keys)
    outcome = scene.outcome(run)
    outcome.pop("text")
    results[name] = outcome

    return run

# The active mesh is picked from, and the other selected object is moved.
box, other = two()
picked("center align", "object.relay_center_align", [scene.FINISH] + click((0, 0, 1)) + [scene.FINISH])
results["center align"]["moved to"] = [round(value, 3) for value in other.matrix_world.translation]
box, other = two()
keys = click((-1, -1, 1)) + click((1, 1, 1)) + [scene.FINISH]
picked("two point align", "object.relay_two_point_align", keys)
results["two point align"]["moved to"] = [round(value, 3) for value in other.matrix_world.translation]
box, other = two()
keys = click((-1, -1, 1)) + click((1, -1, 1)) + click((1, 1, 1)) + [scene.FINISH]
picked("three point align", "object.relay_three_point_align", keys)
results["three point align"]["moved to"] = [round(value, 3) for value in other.matrix_world.translation]
box, other = two()
picked("align cancelled", "object.relay_center_align", click((0, 0, 1)) + [scene.CANCEL])
results["align cancelled"]["moved to"] = [round(value, 3) for value in other.matrix_world.translation]

box = one()
picked("geometry lift", "object.relay_geometry_lift", click((0, 0, 1)) + [scene.FINISH])
results["geometry lift"]["objects"] = [
    [obj.name, len(obj.data.vertices), len(obj.data.polygons), obj.select_get()] for obj in bpy.data.objects
]

box = one()
picked("sketch surface", "view3d.relay_sketch_surface", click((0, 0, 1)) + [scene.FINISH])
with scenes.view_3d():
    results["sketch surface"]["cursor"] = [round(value, 3) for value in scenes.CONTEXT.scene.cursor.location]
    results["sketch surface"]["view"] = scenes.CONTEXT.space_data.region_3d.view_perspective

# With nothing selected, the grid faces the view at the 3D cursor, so its points lie along the view's axes.
scene.fresh_scene()
with scenes.view_3d():
    rotation = scenes.CONTEXT.space_data.region_3d.view_rotation.copy()
cursor = scenes.CONTEXT.scene.cursor.location.copy()
across, up = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0))
keys = [scene.FINISH]
for point in (cursor, cursor + across * 0.5, cursor + across * 0.5 + up * 0.5):
    keys += click(point)
picked("draw shape", "object.relay_draw_shape", keys + [scene.FINISH])
results["draw shape"]["objects"] = [
    [obj.name, len(obj.data.vertices), len(obj.data.edges), len(obj.data.polygons)] for obj in bpy.data.objects
]

box = one()
before = scene.fingerprint()
picked("light rig", "object.relay_create_light_rig", [scene.FINISH, scene.FINISH])
results["light rig"]["lights"] = sorted(obj.data.type for obj in bpy.data.objects if obj.type == "LIGHT")
box = one()
picked("light rig cancelled", "object.relay_create_light_rig", [scene.FINISH, scene.CANCEL])
results["light rig cancelled"]["restored"] = scene.fingerprint() == before
scenes.record("results", results)
"""
)


def test_the_picking_tools_pick_elements_and_place_what_they_make(blender: Session, tmp_path: Path) -> None:
    results = run_script(blender, tmp_path, PICKING_SCRIPT)["results"]
    clean = {"reports": [], "draw errors": [], "handlers left": 0}

    for name, result in results.items():
        assert {key: result[key] for key in clean} == clean or name.startswith(("center", "light rig")), name
        assert result["draw errors"] == [] and result["handlers left"] == 0, name

    assert results["center align"]["reports"] == [[["WARNING"], "Pick a face, an edge, or a vertex first"]]
    assert results["center align"]["results"][-1] == ["FINISHED"]
    assert results["center align"]["moved to"] == [0.0, 0.0, 1.0]
    assert results["two point align"]["moved to"] == [0.0, 0.0, 1.0]
    assert results["three point align"]["moved to"] == [0.333, -0.333, 1.0]
    assert results["align cancelled"]["results"][-1] == ["CANCELLED"]
    assert results["align cancelled"]["moved to"] == [3.0, 0.0, 0.0]
    assert results["geometry lift"]["objects"] == [["Box", 8, 6, False], ["Box.001", 4, 1, True]]
    assert results["sketch surface"]["cursor"] == [0.0, 0.0, 1.0]
    assert results["sketch surface"]["view"] == "ORTHO"
    assert results["draw shape"]["objects"] == [["Shape", 3, 2, 0]]
    assert results["light rig"]["results"][-1] == ["FINISHED"]
    assert len(results["light rig"]["lights"]) > 0
    assert results["light rig cancelled"]["results"][-1] == ["CANCELLED"]
    assert results["light rig cancelled"]["restored"]


RECALL_SCRIPT = (
    PRELUDE
    + """
recall = scenes.addon("modules.core.recall")

for idname, setup in TOOLS.items():
    if setup is not one and setup is not two:
        continue

    box = setup()
    box = box[0] if isinstance(box, tuple) else box
    scene.drive(idname, [scene.FINISH])
    scenes.make_active([box])
    added = box.modifiers[-1]
    entries = recall.recall_entries_for(added)
    result = results[idname] = {"entries": [entry.idname for entry in entries]}

    if len(entries) != 1:
        continue

    entry = entries[0]
    before = scene.fingerprint()
    recalled = scene.drive(entry.idname, [scene.CANCEL], **entry.properties)
    result["cancelled"] = [recalled.results[-1], scene.fingerprint() == before]
    recalled = scene.drive(entry.idname, [scene.STEP_UP, scene.FINISH], **entry.properties)
    result["changed"] = [recalled.results[-1], len(box.modifiers), scene.fingerprint() != before]
    with scenes.view_3d():
        events = [scene.event("NONE", "NOTHING", ctrl=True)]
        deleted = scenes.drive_events(scenes.operator_classes()[entry.idname], events, **entry.properties)
    result["deleted"] = [deleted.results[-1], [modifier.name for modifier in box.modifiers]]

box = editing("FACE", [1])()
scene.drive("mesh.relay_mesh_attribute", [scene.FINISH])
name = next(attribute.name for attribute in box.data.attributes if attribute.name.startswith("Relay_"))
before = scene.fingerprint()
keys = [scene.STEP_UP, scene.FINISH]
recalled = scene.drive("mesh.relay_mesh_attribute", keys, recall_mode=True, attribute_name=name)
results["attribute"] = [recalled.results[-1], scene.fingerprint() != before, name in box.data.attributes]
leave()

box = editing("VERTEX", [0, 1])()
scene.drive("mesh.relay_vertex_group", [scene.FINISH])
name = box.vertex_groups[0].name
recalled = scene.drive("mesh.relay_vertex_group", [scene.CANCEL], recall_mode=True, vertex_group_name=name)
results["vertex group"] = [recalled.results[-1], [group.name for group in box.vertex_groups]]
leave()
scenes.record("results", results)
"""
)


# The Modify menu reopens a modifier through the entry `recall_entries_for` gives it. Recalling changes
# that modifier instead of adding one, a cancel leaves it as it was, and a Ctrl-click deletes it.
def test_each_modifier_is_recalled_by_the_tool_that_made_it(blender: Session, tmp_path: Path) -> None:
    results = run_script(blender, tmp_path, RECALL_SCRIPT)["results"]
    modifiers = {idname: result for idname, result in results.items() if "." in idname}

    for idname, result in modifiers.items():
        assert result["entries"] == [idname], idname
        assert result["cancelled"] == [["CANCELLED"], True], idname
        assert result["changed"][0] == ["FINISHED"] and result["changed"][2], idname
        assert result["deleted"][0] == ["FINISHED"], idname

    assert results["attribute"] == [["FINISHED"], True, True]
    assert results["vertex group"][0] == ["CANCELLED"]


# A second smooth by angle modifier has no use, so the tool only adds one to the selected meshes without
# one, and cancels if every selected mesh has one. Blender's own smooth by angle group counts too.
SMOOTH_SCRIPT = (
    PRELUDE
    + """
def smooth(objects):
    scenes.make_active(objects)
    run = scene.drive("object.relay_smooth_by_angle", [scene.FINISH])
    return [run.results[-1], run.reports, [len(obj.modifiers) for obj in objects]]

results = {}
box, other = one(), scene.cube("Other", centre=(4, 0, 0))
results["both"] = smooth([box, other])
results["again"] = smooth([box, other])
third = scene.cube("Third", centre=(8, 0, 0))
results["only the new one"] = smooth([box, third])
blender = scene.cube("Blender", centre=(0, 4, 0))
blender_modifier = blender.modifiers.new("Smooth by Angle", "NODES")
blender_modifier.node_group = bpy.data.node_groups.new("Smooth by Angle", "GeometryNodeTree")
results["blender's own"] = smooth([blender])
scenes.record("results", results)
"""
)


def test_smooth_by_angle_is_only_added_to_meshes_without_one(blender: Session, tmp_path: Path) -> None:
    results = run_script(blender, tmp_path, SMOOTH_SCRIPT)["results"]
    already = [["INFO"], "The selected objects already carry a smooth by angle modifier"]

    assert results["both"] == [["FINISHED"], [], [1, 1]]
    assert results["again"] == [["CANCELLED"], [already], [1, 1]]
    assert results["only the new one"] == [["FINISHED"], [], [1, 1]]
    assert results["blender's own"] == [["CANCELLED"], [already], [1]]
