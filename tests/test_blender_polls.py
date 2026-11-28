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
from tooling.lib.blender_session import Session, run, snapshot


SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"

# Each state records every operator's poll message in the 3D Viewport. Each operator is also polled through
# `bpy.ops`, to check that the plain copies `poll_message` calls pass and fail as the registered operators do.
SCRIPT = """
import bpy
import contextlib
scenes.clear_scene()
scene = relay_scenes
states = {}
disagreements = []

def capture(name, editor=scenes.view_3d):
    with editor():
        states[name] = scenes.poll_messages()
        for idname, message in states[name].items():
            if (message is None) != scenes.polls(idname):
                disagreements.append([name, idname])

capture("object mode, nothing selected")
capture("outside the 3D Viewport", contextlib.nullcontext)
box = scene.cube("Box")
scenes.make_active([box])
capture("object mode, one mesh")
cutter = scene.cube("Cutter", 1.0, (1.0, 1.0, 1.0))
scenes.make_active([box, cutter])
capture("object mode, two meshes")
scene.drive("object.relay_boolean_standard", [scene.FINISH])
scenes.make_active([cutter])
capture("object mode, a util")
scenes.make_active([box])
capture("object mode, a mesh with modifiers")
path = scene.curve("Path", [(0, 0, 0), (1, 0, 0), (2, 1, 0)])
scenes.make_active([path])
capture("object mode, a curve")

scenes.edit([box])
for domain, elements in (("VERTEX", [0]), ("EDGE", [(0, 1)]), ("FACE", [1])):
    scene.select(box, domain, elements)
    capture(f"edit mesh, {domain.lower()} mode")
scenes.leave_edit()
scenes.edit([box, cutter])
capture("edit mesh, two meshes")
scenes.leave_edit()

scenes.record("states", states)
scenes.record("disagreements", disagreements)
"""


# A poll message is what users read when a button is greyed out, so each one is pinned for every operator in every
# state. A change to a poll that changes any message, or whether any poll passes, appears in the snapshot's diff.
def test_every_poll_message_matches_the_snapshot(blender: Session, tmp_path: Path) -> None:
    results = run(blender, SCRIPT, tmp_path).results
    states = results["states"]

    assert results["disagreements"] == []
    assert states == snapshot(SNAPSHOTS / "polls.json", states)
