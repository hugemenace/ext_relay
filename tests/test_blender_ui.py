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


import tomllib

from pathlib import Path
from tooling.lib.blender_session import Session, run


MANIFEST = Path(__file__).resolve().parents[1] / "blender_manifest.toml"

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


# The General tab starts with the native module's state, up to the first separator. Without
# the module, it names the binary it expected, so a user can report what is missing.
NATIVE_STATE_SCRIPT = """
from pathlib import Path
native = scenes.addon("modules.native")
general_tab = scenes.addon("modules.preferences.general_tab")
binary = scenes.addon("common.native").binary_path(Path(native.__file__).parent)
loaded = native.NATIVE_AVAILABLE
states = {}

def capture(name):
    items, problems = [], []
    general_tab.draw_general(scenes.LayoutRecorder(scenes.CONTEXT, problems, name, items), scenes.preferences())
    end = next(index for index, item in enumerate(items) if item.get("item") == "separator")
    states[name] = {"items": items[: end + 1], "problems": problems}

capture("loaded")
native.NATIVE_AVAILABLE = False
capture("missing")
native.NATIVE_AVAILABLE = loaded
scenes.record("states", states)
scenes.record("binary", str(binary))
"""


def label(text: str, **options: object) -> dict[str, object]:
    return {"item": "label", "text": text, **options}


def test_the_general_tab_shows_whether_the_native_module_loaded(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, NATIVE_STATE_SCRIPT, tmp_path)
    states, binary = outcome.results["states"], outcome.results["binary"]
    version = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    missing = "Relay's native module failed to load — predictions are disabled until it does."
    row = {"layout": "row", "settings": {"alert": True}, "items": [label(missing, icon="ERROR")]}
    column = {"layout": "column", "align": True, "settings": {}, "items": [row, label(f"Expected: {binary}")]}

    assert outcome.errors == []
    assert {name: state["problems"] for name, state in states.items()} == {"loaded": [], "missing": []}
    assert states["loaded"]["items"] == [
        label(f"Native module loaded — v{version}", icon="CHECKMARK"), {"item": "separator"},
    ]
    assert states["missing"]["items"] == [
        {"layout": "box", "settings": {}, "items": [column]},
        {"item": "separator"},
    ]
