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

# Every tool of the mode is in the tools submenu, and is listed in the Create menu itself
# while predictions are off, so both draw what the Create menu drew before it had predictions.
# Some entries are only listed in one mesh select mode, so edit mode is drawn in each select
# mode. The submenus that hold the predicted tools are drawn too, to compare their buttons.
SCRIPT = """
scenes.clear_scene()
scene = relay_scenes
preferences = scenes.preferences()
classes = scenes.addon_classes()
menu, tools = classes["RELAY_MT_main"], classes["RELAY_MT_tools"]
states = {}
SUBMENUS = ("RELAY_MT_primitive", "RELAY_MT_sketch", "RELAY_MT_bevel", "RELAY_MT_replicate", "RELAY_MT_shade")
submenus = {name: scenes.record_draw(classes[name])["items"] for name in SUBMENUS}

# The predictions are cached until a depsgraph update marks them stale, so the depsgraph is updated first.
def capture(name):
    scenes.CONTEXT.view_layer.update()
    with scenes.view_3d():
        preferences.enable_predictions = True
        predicted = scenes.record_draw(menu)
        preferences.enable_predictions = False
        unpredicted = scenes.record_draw(menu)
        states[name] = {"predicted": predicted, "unpredicted": unpredicted, "tools": scenes.record_draw(tools)}

capture("object mode, nothing selected")
box = scene.cube("Box")
box.select_set(False)
capture("object mode, a mesh not selected")
scenes.make_active([box])
capture("object mode, a mesh")
scenes.edit([box])
for domain, elements in (("VERTEX", [0]), ("EDGE", [(0, 1)]), ("FACE", [1])):
    scene.select(box, domain, elements)
    capture(f"edit mesh, {domain.lower()} mode")
scenes.leave_edit()
scenes.record("states", states)
scenes.record("submenus", submenus)
"""


def tools_link(label: str) -> list[dict[str, object]]:
    return [{"menu": "RELAY_MT_tools", "text": label, "icon": "MENU_PANEL"}]


def button(items: list[dict[str, object]], text: str) -> dict[str, object]:
    return next(item for item in items if item.get("text") == text)


# The Create menu is what F opens, so what it draws in each state is pinned. With predictions on, the menu lists its
# predictions, then links to the tools submenu. Each prediction is drawn exactly as its submenu draws the same tool.
def test_the_create_menu_matches_the_snapshot(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    states = outcome.results["states"]
    drawn = {
        f"{name}: {kind}": [state[kind]["state"], state[kind]["problems"]]
        for name, state in states.items()
        for kind in ("predicted", "unpredicted", "tools")
    }
    unpredicted = {name: state["unpredicted"]["items"] for name, state in states.items()}

    assert outcome.errors == []
    assert {name: result for name, result in drawn.items() if result != ["drawn", []]} == {}
    assert unpredicted == snapshot(SNAPSHOTS / "create-menu.json", unpredicted)
    assert {name: state["tools"]["items"] for name, state in states.items()} == unpredicted
    submenus = outcome.results["submenus"]
    nothing_selected = [
        button(submenus["RELAY_MT_primitive"], "Create Vertex"),
        button(submenus["RELAY_MT_primitive"], "Create Plane"),
        button(submenus["RELAY_MT_primitive"], "Create Cube"),
        button(submenus["RELAY_MT_sketch"], "Draw Shape"),
        {"item": "separator"},
        *tools_link("Object Tools..."),
    ]
    a_mesh = [
        button(submenus["RELAY_MT_bevel"], "Edge Bevel"),
        button(submenus["RELAY_MT_replicate"], "Circular Array"),
        button(submenus["RELAY_MT_replicate"], "Linear Array"),
        button(submenus["RELAY_MT_replicate"], "Mirror"),
        button(submenus["RELAY_MT_shade"], "Smooth By Angle"),
        {"item": "separator"},
        *tools_link("Object Tools..."),
    ]

    # Each prediction in edit mode is drawn as the tools submenu draws the same tool in that select mode.
    def edit_mesh(name: str, labels: list[str]) -> list[dict[str, object]]:
        tools = states[name]["tools"]["items"]

        return [*(button(tools, label) for label in labels), {"item": "separator"}, *tools_link("Mesh Tools...")]

    assert {name: state["predicted"]["items"] for name, state in states.items()} == {
        "object mode, nothing selected": nothing_selected,
        "object mode, a mesh not selected": nothing_selected,
        "object mode, a mesh": a_mesh,
        "edit mesh, vertex mode": edit_mesh(
            "edit mesh, vertex mode", ["Set Origin", "Create Vertex Group", "Create Vertex Attribute"],
        ),
        "edit mesh, edge mode": edit_mesh(
            "edit mesh, edge mode", ["Set Edge Length", "Mark Sharp & Seam", "Set Origin", "Create Edge Attribute"],
        ),
        "edit mesh, face mode": edit_mesh(
            "edit mesh, face mode", ["Set Quad Size", "Set Origin", "Create Face Attribute"],
        ),
    }
