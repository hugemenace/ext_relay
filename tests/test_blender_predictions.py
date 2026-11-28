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


from pathlib import Path
from tooling.lib.blender_session import Session, run


# Each state selects its objects in object mode and records the labels of the operators the
# Create menu predicts. The predictions are cached until a depsgraph update marks them stale,
# so each state updates the depsgraph first, as Blender does after every change in the UI.
SCRIPT = """
import bpy
scene = relay_scenes
menu = scenes.addon_classes()["RELAY_MT_main"]
native = scenes.addon("modules.native")
scenes.preferences().enable_predictions = True
predicted = {}

# The first object is made active, unless another, unselected object is given as the active one. The tools submenu
# is always linked, so it is left out.
def capture(name, objects, active=None):
    scenes.make_active(objects)
    if active is not None:
        scenes.CONTEXT.view_layer.objects.active = active
    scenes.CONTEXT.view_layer.update()
    with scenes.view_3d():
        drawn = scenes.record_draw(menu)
    links = [item for item in drawn["items"] if "operator" in item or item.get("menu") not in (None, "RELAY_MT_tools")]
    predicted[name] = [item["text"] for item in links] + drawn["problems"]

def path(name, points):
    return scene.mesh_object(name, points, [], [(index, index + 1) for index in range(len(points) - 1)])

def empty(name, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.location = location
    scenes.CONTEXT.scene.collection.objects.link(obj)
    return obj

def quad(name, points):
    return scene.mesh_object(name, points, [(0, 1, 2, 3)])

RECTANGLE = [(0, 0, 0), (2, 0, 0), (2, 1, 0), (0, 1, 0)]
STATES = {
    "a planar path": lambda: [path("Path", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (2, 1, 0)])],
    "a twisted path": lambda: [path("Path", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1)])],
    "a rectangle": lambda: [quad("Rectangle", RECTANGLE)],
    "a parallelogram": lambda: [quad("Parallelogram", [(0, 0, 0), (2, 0, 0), (2.5, 1, 0), (0.5, 1, 0)])],
    "a strip of faces": lambda: [scene.mesh_object(
        "Strip", [(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 0), (1, 1, 0), (2, 1, 0)], [(0, 1, 4, 3), (1, 2, 5, 4)],
    )],
    "a cube": lambda: [scene.cube("Box")],
    "two cubes": lambda: [scene.cube("Box"), scene.cube("Other", centre=(4, 0, 0))],
    "a cube and a rectangle": lambda: [scene.cube("Box"), quad("Rectangle", RECTANGLE)],
    "a curve": lambda: [scene.curve("Curve", [(0, 0, 0), (1, 0, 0), (1, 1, 0)])],
    "two overlapping cubes": lambda: [scene.cube("Box"), scene.cube("Cutter", centre=(1, 1, 1))],
    "three overlapping cubes": lambda: [
        scene.cube("Box"), scene.cube("Cutter", centre=(1, 1, 1)), scene.cube("Other", centre=(-1, 0, 0)),
    ],
    "three cubes apart": lambda: [scene.cube(name, centre=(index * 4, 0, 0)) for index, name in enumerate("ABC")],
    "a cube and a cutter inside it": lambda: [scene.cube("Box"), scene.cube("Cutter", size=0.5)],
    "a cube and a plane through it": lambda: [
        scene.cube("Box"), quad("Plane", [(-2, -2, 0.5), (2, -2, 0.5), (2, 2, 0.5), (-2, 2, 0.5)]),
    ],
    "a cube, a cutter through it and a cutter apart from it": lambda: [
        scene.cube("Box"), scene.cube("Cutter", centre=(1, 0, 0)), scene.cube("Other", centre=(0, 5, 0)),
    ],
    "a cube and an empty overlapping it": lambda: [scene.cube("Box"), empty("Empty")],
}

for name, build in STATES.items():
    scene.fresh_scene()
    capture(name, build())

scene.fresh_scene()
rectangle = quad("Rectangle", RECTANGLE)
capture("a rectangle", [rectangle])
rectangle.data.vertices[3].co.z = 1
rectangle.data.update()
capture("the rectangle, lifted at one corner", [rectangle])

# Each modifier changes the shape the next tool is predicted from, as Relay's own tools do.
scene.fresh_scene()
plane = quad("Plane", RECTANGLE)
bevel = plane.modifiers.new("Bevel", "BEVEL")
bevel.affect = "VERTICES"
bevel.width = 0.2
bevel.segments = 4
capture("a rectangle with its corners bevelled", [plane])
plane.modifiers.new("Solidify", "SOLIDIFY")
capture("a rectangle with its corners bevelled, solidified", [plane])
scene.fresh_scene()
profile = path("Profile", [(1, 0, 0), (1.5, 0, 0.5), (1, 0, 1)])
profile.modifiers.new("Screw", "SCREW")
capture("a planar path, revolved", [profile])
scene.fresh_scene()
outline = path("Outline", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (2, 1, 0)])
extrusion = outline.modifiers.new("Extrude", "SCREW")
extrusion.angle = 0
extrusion.screw_offset = 1
extrusion.steps = 1
capture("a planar path, extruded", [outline])
outline.modifiers.new("Solidify", "SOLIDIFY")
capture("a planar path, extruded and solidified", [outline])

# The align tools need the active object to be one of the two selected, and to be a mesh.
scene.fresh_scene()
pair = [scene.cube("Box"), scene.cube("Other", centre=(4, 0, 0))]
capture("two cubes, with an unselected active object", pair, scene.cube("Unselected", centre=(8, 0, 0)))
scene.fresh_scene()
capture("an empty and a cube, with the empty active", [empty("Empty"), scene.cube("Box")])
scene.fresh_scene()
capture("a cube and an empty apart, with the cube active", [scene.cube("Box"), empty("Empty", (5, 0, 0))])

# An array of touching copies leaves vertices on top of each other, unless the array merges them itself.
scene.fresh_scene()
strip = quad("Strip", RECTANGLE)
copies = strip.modifiers.new("Array", "ARRAY")
capture("a plane with an array of touching copies", [strip])
copies.use_merge_vertices = True
capture("a plane with an array that merges its copies", [strip])
scene.fresh_scene()
row = scene.cube("Row")
row.modifiers.new("Array", "ARRAY")
capture("two cubes apart, one with an array of touching copies", [row, scene.cube("Box", centre=(0, 5, 0))])

# Smooth By Angle and Weighted Normals each add their modifier to the selected meshes without one, so each is
# predicted if a selected mesh would get one. Blender's own smooth by angle group counts, by its name.
assets = scenes.addon("modules.lib.assets")
def smoothed(name, centre=(0, 0, 0)):
    obj = scene.cube(name, centre=centre)
    assets.add_nodes_modifier(obj, "Relay.SmoothByAngle")
    return obj
# Each group passes its geometry straight through, so the cube keeps its shape.
def nodes(obj, group_name):
    group = bpy.data.node_groups.new(group_name, "GeometryNodeTree")
    group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    group_input, group_output = group.nodes.new("NodeGroupInput"), group.nodes.new("NodeGroupOutput")
    group.links.new(group_input.outputs[0], group_output.inputs[0])
    modifier = obj.modifiers.new("Nodes", "NODES")
    modifier.node_group = group
    return obj
scene.fresh_scene()
capture("a cube with Relay's smooth by angle", [smoothed("Box")])
scene.fresh_scene()
bpy.data.node_groups.new("Smooth by Angle", "GeometryNodeTree").use_fake_user = True
blender_smoothed = nodes(scene.cube("Box"), "Smooth by Angle")
capture("a cube with Blender's smooth by angle, numbered", [blender_smoothed])
blender_smoothed.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
capture("a cube with smooth by angle and weighted normals", [blender_smoothed])
scene.fresh_scene()
capture("two cubes apart, one with smooth by angle", [smoothed("Box"), scene.cube("Other", centre=(4, 0, 0))])
scene.fresh_scene()
capture("a cube with another node group", [nodes(scene.cube("Box"), "Scatter")])

# Name Sync is only predicted if renaming the data would leave it matching its object.
scene.fresh_scene()
renamed = scene.cube("Box")
renamed.name = "Renamed"
capture("a cube renamed from its mesh", [renamed])
scenes.call("object.relay_name_sync")
capture("the renamed cube, once synced", [renamed])
scene.fresh_scene()
bpy.data.meshes.new("Taken").use_fake_user = True
taken = scene.cube("Box")
taken.name = "Taken"
capture("a cube renamed to another mesh's name", [taken])
scene.fresh_scene()
original = scene.cube("Box")
copy = bpy.data.objects.new("Copy", original.data)
scenes.CONTEXT.scene.collection.objects.link(copy)
capture("a copy sharing a mesh named after the original", [copy])
original.data.name = "Shared"
capture("a copy sharing a mesh named after neither", [copy])
scene.fresh_scene()
light = bpy.data.objects.new("Lamp", bpy.data.lights.new("Light", "POINT"))
scenes.CONTEXT.scene.collection.objects.link(light)
capture("a light renamed from its data", [light])
scene.fresh_scene()
import os, tempfile
library = os.path.join(tempfile.mkdtemp(), "library.blend")
bpy.data.libraries.write(library, {bpy.data.meshes.new("Linked")})
for mesh in [mesh for mesh in bpy.data.meshes if mesh.name == "Linked"]:
    bpy.data.meshes.remove(mesh)
with bpy.data.libraries.load(library, link=True) as (source, target):
    target.meshes = ["Linked"]
holder = bpy.data.objects.new("Holder", bpy.data.meshes["Linked", library])
scenes.CONTEXT.scene.collection.objects.link(holder)
capture("an object holding linked mesh data", [holder])

# Each bevel tool is predicted if every selected mesh has a limit that the tool would list: a Relay vertex attribute or
# any vertex group for Vertex Bevel, and a Relay edge attribute for Edge Bevel. A parallelogram predicts neither shape.
PARALLELOGRAM = [(0, 0, 0), (2, 0, 0), (2.5, 1, 0), (0.5, 1, 0)]
def limited(name, centre=(0, 0, 0), group=None, point=None, edge=None):
    obj = quad(name, [(x + centre[0], y + centre[1], z + centre[2]) for x, y, z in PARALLELOGRAM])
    if group is not None:
        obj.vertex_groups.new(name=group)
    if point is not None:
        obj.data.attributes.new(point, "FLOAT", "POINT")
    if edge is not None:
        obj.data.attributes.new(edge, "FLOAT", "EDGE")
    return obj
LIMIT_STATES = {
    "a parallelogram with a vertex group": lambda: [limited("Plane", group="Group")],
    "a parallelogram with a Relay vertex attribute": lambda: [limited("Plane", point="Relay_PointAttribute")],
    "a parallelogram with a Relay edge attribute": lambda: [limited("Plane", edge="Relay_EdgeAttribute")],
    "a parallelogram with other attributes": lambda: [limited("Plane", point="Weight", edge="Crease")],
    "a parallelogram with a Relay edge attribute on its points": lambda: [
        limited("Plane", point="Relay_EdgeAttribute"),
    ],
    "two parallelograms sharing a vertex group": lambda: [
        limited("Plane", group="Group"), limited("Other", (4, 0, 0), group="Group"),
    ],
    "two parallelograms with different vertex groups": lambda: [
        limited("Plane", group="Group"), limited("Other", (4, 0, 0), group="Other"),
    ],
    "two parallelograms, one with a Relay edge attribute": lambda: [
        limited("Plane", edge="Relay_EdgeAttribute"), limited("Other", (4, 0, 0)),
    ],
    "a parallelogram with a vertex group and an empty": lambda: [limited("Plane", group="Group"), empty("Empty")],
}
for name, build in LIMIT_STATES.items():
    scene.fresh_scene()
    capture(name, build())

# The meshes are tested in world space, with their modifiers applied, as the boolean sees them.
scene.fresh_scene()
box, cutter = scene.cube("Box"), scene.cube("Cutter")
cutter.location = (5, 0, 0)
capture("two cubes apart", [box, cutter])
cutter.location = (1, 0, 0)
capture("two cubes, one moved onto the other", [box, cutter])
scene.fresh_scene()
box, cutter = scene.cube("Box"), scene.cube("Cutter", centre=(6, 0, 0))
array = box.modifiers.new("Array", "ARRAY")
array.count = 3
capture("a cube whose array reaches another", [box, cutter])

# In edit mode, the elements are selected in the given select mode. The predictions come from the active object.
def capture_edit(name, obj, domain, elements):
    scene.select(obj, domain, elements)
    scenes.CONTEXT.view_layer.update()
    with scenes.view_3d():
        drawn = scenes.record_draw(menu)
    links = [item for item in drawn["items"] if "operator" in item or item.get("menu") not in (None, "RELAY_MT_tools")]
    predicted[name] = [item["text"] for item in links] + drawn["problems"]

# The cube's vertices 0 and 1 share an edge, and vertices 0 and 3 are opposite corners of its bottom face. Its bottom
# and top faces, 0 and 1, share no vertex, and faces 0 and 2 share an edge.
scene.fresh_scene()
box = scene.cube("Box")
scenes.edit([box])
capture_edit("edit mode, no vertices", box, "VERTEX", [])
capture_edit("edit mode, one vertex", box, "VERTEX", [0])
capture_edit("edit mode, two vertices on an edge", box, "VERTEX", [0, 1])
capture_edit("edit mode, two opposite vertices", box, "VERTEX", [0, 3])
capture_edit("edit mode, three vertices", box, "VERTEX", [0, 1, 3])
capture_edit("edit mode, no edges", box, "EDGE", [])
capture_edit("edit mode, one edge", box, "EDGE", [(0, 1)])
capture_edit("edit mode, two edges apart", box, "EDGE", [(0, 1), (6, 7)])
capture_edit("edit mode, two edges sharing a vertex", box, "EDGE", [(0, 1), (1, 3)])
with scenes.view_3d():
    scenes.call("mesh.relay_mark_sharp_and_seam")
capture_edit("edit mode, two edges marked sharp and seam", box, "EDGE", [(0, 1), (1, 3)])
capture_edit("edit mode, a marked edge and an unmarked edge", box, "EDGE", [(0, 1), (4, 5)])
capture_edit("edit mode, no faces", box, "FACE", [])
capture_edit("edit mode, one face", box, "FACE", [0])
capture_edit("edit mode, two faces apart", box, "FACE", [0, 1])
capture_edit("edit mode, two faces sharing an edge", box, "FACE", [0, 2])
box.data.materials.append(bpy.data.materials.new("Material"))
capture_edit("edit mode, one face, with a material slot", box, "FACE", [0])
scenes.leave_edit()

scene.fresh_scene()
loose = scene.mesh_object("Loose", [(0, 0, 0), (0, 0, 0), (1, 0, 0)], [], [(0, 2)])
triangle = scene.mesh_object("Triangle", [(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)])
scenes.edit([loose])
capture_edit("edit mode, two vertices in one position", loose, "VERTEX", [0, 1])
scenes.leave_edit()
scenes.edit([triangle])
capture_edit("edit mode, a triangle", triangle, "FACE", [0])
scenes.leave_edit()

# Set Origin moves every mesh in edit mode, but the other tools edit one mesh. A mesh that
# another object shares cannot have its origin set, because its vertices would move for both.
scene.fresh_scene()
first, second = scene.cube("First"), scene.cube("Second", centre=(4, 0, 0))
scenes.edit([first, second])
capture_edit("edit mode, two meshes, one face", first, "FACE", [0])
scenes.leave_edit()
scene.fresh_scene()
original = scene.cube("Box")
scenes.CONTEXT.scene.collection.objects.link(bpy.data.objects.new("Copy", original.data))
scenes.edit([original])
capture_edit("edit mode, a shared mesh, one face", original, "FACE", [0])
scenes.leave_edit()

loaded = native.NATIVE_AVAILABLE
native.NATIVE_AVAILABLE = False
scene.fresh_scene()
capture("a cube, without the native module", [scene.cube("Box")])
native.NATIVE_AVAILABLE = loaded

scenes.record("predicted", predicted)
"""

CLOSED_SHAPE = ["Edge Bevel", "Circular Array", "Linear Array", "Mirror"]
OPEN_SHAPE = ["Solidify", *CLOSED_SHAPE]
BOOLEANS = ["Difference", "Intersect", "Union"]
# Smooth By Angle is predicted near the end of the list, for a mesh with faces and no smooth by angle modifier yet.
SMOOTH = "Smooth By Angle"
# Circular Array takes at most two objects.
WITHOUT_CIRCULAR_ARRAY = ["Edge Bevel", "Linear Array", "Mirror"]
# What any selection predicts in each select mode, once the tools that need a particular selection are left out.
VERTICES = ["Set Origin", "Create Vertex Group", "Create Vertex Attribute"]
EDGES = ["Set Origin", "Create Edge Attribute"]
FACES = ["Set Origin", "Create Face Attribute"]


# The tools each shape predicts, in the order the Create menu lists them. The shape is read with
# the modifiers applied. A shape is only predicted if every selected object has it, and none is
# predicted if a selected object is not a mesh, or the native module is missing. The booleans are
# predicted if every other selected mesh meets the active mesh, the first in each state. The
# Align menu is predicted last if two objects are selected and the active one is a selected mesh.
def test_each_shape_predicts_its_tools(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)

    assert outcome.errors == []
    assert outcome.results["predicted"] == {
        "a planar path": ["Path Extrude", "Revolve", "Path Smooth"],
        "a twisted path": ["Path Smooth"],
        "a rectangle": ["Solidify", "Revolve", "Vertex Bevel", SMOOTH],
        "a parallelogram": ["Solidify", "Revolve", SMOOTH],
        "a strip of faces": ["Solidify", "Revolve", SMOOTH],
        "a cube": [*CLOSED_SHAPE, SMOOTH],
        "two cubes": [*CLOSED_SHAPE, SMOOTH, "Align"],
        "a cube and a rectangle": [*BOOLEANS, SMOOTH, "Align"],
        "a curve": [],
        "the rectangle, lifted at one corner": [*OPEN_SHAPE, SMOOTH],
        "a rectangle with its corners bevelled": ["Solidify", "Revolve", SMOOTH],
        "a rectangle with its corners bevelled, solidified": [*CLOSED_SHAPE, SMOOTH],
        "a planar path, revolved": [*OPEN_SHAPE, SMOOTH],
        "a planar path, extruded": [*OPEN_SHAPE, SMOOTH],
        "a planar path, extruded and solidified": [*CLOSED_SHAPE, SMOOTH],
        "two overlapping cubes": [*BOOLEANS, *CLOSED_SHAPE, SMOOTH, "Align"],
        "three overlapping cubes": [*BOOLEANS, *WITHOUT_CIRCULAR_ARRAY, SMOOTH],
        "three cubes apart": [*WITHOUT_CIRCULAR_ARRAY, SMOOTH],
        "a cube and a cutter inside it": [*BOOLEANS, *CLOSED_SHAPE, SMOOTH, "Align"],
        "a cube and a plane through it": [*BOOLEANS, SMOOTH, "Align"],
        "a cube, a cutter through it and a cutter apart from it": [*WITHOUT_CIRCULAR_ARRAY, SMOOTH],
        "a cube and an empty overlapping it": ["Align"],
        "two cubes, with an unselected active object": [*CLOSED_SHAPE, SMOOTH],
        "an empty and a cube, with the empty active": [],
        "a cube and an empty apart, with the cube active": ["Align"],
        "two cubes apart": [*CLOSED_SHAPE, SMOOTH, "Align"],
        "two cubes, one moved onto the other": [*BOOLEANS, *CLOSED_SHAPE, SMOOTH, "Align"],
        "a cube whose array reaches another": ["Weld", *BOOLEANS, *CLOSED_SHAPE, SMOOTH, "Align"],
        "a plane with an array of touching copies": ["Weld", "Solidify", "Revolve", SMOOTH],
        "a plane with an array that merges its copies": ["Solidify", "Revolve", SMOOTH],
        "two cubes apart, one with an array of touching copies": ["Weld", *CLOSED_SHAPE, SMOOTH, "Align"],
        "a cube, without the native module": [SMOOTH],
        "a cube with Relay's smooth by angle": [*CLOSED_SHAPE, "Weighted Normals"],
        "a cube with Blender's smooth by angle, numbered": [*CLOSED_SHAPE, "Weighted Normals"],
        "a cube with smooth by angle and weighted normals": CLOSED_SHAPE,
        "two cubes apart, one with smooth by angle": [*CLOSED_SHAPE, SMOOTH, "Weighted Normals", "Align"],
        "a cube with another node group": [*CLOSED_SHAPE, SMOOTH],
        "a cube renamed from its mesh": [*CLOSED_SHAPE, SMOOTH, "Name Sync"],
        "the renamed cube, once synced": [*CLOSED_SHAPE, SMOOTH],
        "a cube renamed to another mesh's name": [*CLOSED_SHAPE, SMOOTH],
        "a copy sharing a mesh named after the original": [*CLOSED_SHAPE, SMOOTH],
        "a copy sharing a mesh named after neither": [*CLOSED_SHAPE, SMOOTH, "Name Sync"],
        "a light renamed from its data": ["Name Sync"],
        "an object holding linked mesh data": [],
        "a parallelogram with a vertex group": ["Solidify", "Revolve", "Vertex Bevel", SMOOTH],
        "a parallelogram with a Relay vertex attribute": ["Solidify", "Revolve", "Vertex Bevel", SMOOTH],
        "a parallelogram with a Relay edge attribute": ["Solidify", "Edge Bevel", "Revolve", SMOOTH],
        "a parallelogram with other attributes": ["Solidify", "Revolve", SMOOTH],
        "a parallelogram with a Relay edge attribute on its points": ["Solidify", "Revolve", "Vertex Bevel", SMOOTH],
        "two parallelograms sharing a vertex group": ["Solidify", "Revolve", "Vertex Bevel", SMOOTH, "Align"],
        "two parallelograms with different vertex groups": ["Solidify", "Revolve", SMOOTH, "Align"],
        "two parallelograms, one with a Relay edge attribute": ["Solidify", "Revolve", SMOOTH, "Align"],
        "a parallelogram with a vertex group and an empty": ["Align"],
        "edit mode, no vertices": [],
        "edit mode, one vertex": VERTICES,
        "edit mode, two vertices on an edge": ["Set Vertex Distance", *VERTICES],
        "edit mode, two opposite vertices": ["Set Vertex Distance", *VERTICES],
        "edit mode, three vertices": VERTICES,
        "edit mode, two vertices in one position": VERTICES,
        "edit mode, no edges": [],
        "edit mode, one edge": ["Set Edge Length", "Mark Sharp & Seam", *EDGES],
        "edit mode, two edges apart": ["Set Edge Length", "Mark Sharp & Seam", *EDGES],
        "edit mode, two edges sharing a vertex": ["Mark Sharp & Seam", *EDGES],
        "edit mode, two edges marked sharp and seam": EDGES,
        "edit mode, a marked edge and an unmarked edge": ["Set Edge Length", "Mark Sharp & Seam", *EDGES],
        "edit mode, no faces": [],
        "edit mode, one face": ["Set Quad Size", *FACES],
        "edit mode, two faces apart": ["Set Quad Size", *FACES],
        "edit mode, two faces sharing an edge": FACES,
        "edit mode, one face, with a material slot": [
            "Set Quad Size", "Set Origin", "Assign ID Material", "Create Face Attribute",
        ],
        "edit mode, a triangle": FACES,
        "edit mode, two meshes, one face": ["Set Origin"],
        "edit mode, a shared mesh, one face": ["Set Quad Size", "Create Face Attribute"],
    }
