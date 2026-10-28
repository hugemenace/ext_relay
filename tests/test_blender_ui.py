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


from pathlib import Path
from tooling.lib.blender_session import Session, run


# Background Blender cannot draw, so every menu and preferences tab is drawn into a recorder that checks each
# property, operator and menu the draw names against what is registered. The Modify menu lists what Relay can recall,
# so one state has modifiers made by several tools, and the edit mode states an attribute and a vertex group.
SCRIPT = """
import bpy
scenes.clear_scene()
scene = relay_scenes
drawn = {}

def draw(name):
    with scenes.view_3d():
        drawn[name] = scenes.draw_everything()

draw("object mode, nothing selected")
box = scene.cube("Box")
cutter = scene.cube("Cutter", 1.0, (1.0, 1.0, 1.0))
scenes.make_active([box, cutter])
scene.drive("object.relay_boolean_standard", [scene.FINISH])
scenes.make_active([box])
for idname in ("object.relay_edge_bevel", "object.relay_mirror", "object.relay_linear_array", "object.relay_solidify"):
    scene.drive(idname, [scene.FINISH])
draw("object mode, a mesh with modifiers")
scenes.make_active([cutter])
draw("object mode, a util")
scenes.edit([box])
scene.select(box, "FACE", [1])
scene.drive("mesh.relay_mesh_attribute", [scene.FINISH])
scene.select(box, "VERTEX", [0])
scene.drive("mesh.relay_vertex_group", [scene.FINISH])
for domain, elements in (("VERTEX", [0]), ("EDGE", [(0, 1)]), ("FACE", [1])):
    scene.select(box, domain, elements)
    draw(f"edit mesh, {domain.lower()} mode")
scenes.leave_edit()
scenes.record("drawn", drawn)
"""


def test_everything_draws_in_every_mode(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    drawn = outcome.results["drawn"]
    failures = {
        f"{state}: {name}": result
        for state, everything in drawn.items()
        for name, result in everything["drawn"].items()
        if result not in ("drawn", "hidden")
    }

    assert outcome.errors == []
    assert {state: everything["problems"] for state, everything in drawn.items() if everything["problems"]} == {}
    assert failures == {}
