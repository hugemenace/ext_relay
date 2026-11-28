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

SCRIPT = """
import bpy
registered = scenes.registration_snapshot()
registered["keymap items"] = sorted(
    [keymap.name, item.idname, getattr(item.properties, "name", ""), item.type, item.value, item.shift, item.alt]
    for keymap in scenes.CONTEXT.window_manager.keyconfigs.addon.keymaps
    for item in keymap.keymap_items
    if item.idname.split(".")[1].startswith("relay_")
)
scenes.record("version", "{}.{}".format(*bpy.app.version))
scenes.record("registered", registered)
"""


# Idnames and property identifiers are what keymaps, scripts and saved files refer to. If either changes
# by accident, users lose settings or bindings, so every change has to appear in the snapshot's diff.
def test_what_the_add_on_registers_matches_the_snapshot(blender: Session, tmp_path: Path) -> None:
    results = run(blender, SCRIPT, tmp_path).results
    registered = results["registered"]

    assert registered == snapshot(SNAPSHOTS / "registration.json", registered)


def test_each_operator_class_is_named_after_its_idname(blender: Session, tmp_path: Path) -> None:
    script = """
scenes.record("names", [[cls.__name__, idname] for idname, cls in scenes.operator_classes().items()])
"""
    names = run(blender, script, tmp_path).results["names"]
    mismatched = [
        [class_name, idname]
        for class_name, idname in names
        if class_name != "{}_OT_{}".format(idname.split(".")[0].upper(), idname.split(".")[1])
    ]

    assert len(names) > 0
    assert mismatched == []


# The installed zip carries the native module for this machine, so it must load. Otherwise,
# the predictions that need its analysers would be missing without any test failing.
def test_the_native_module_loads(blender: Session, tmp_path: Path) -> None:
    script = """
native = scenes.addon("modules.native")
scenes.record("loaded", [native.NATIVE_AVAILABLE, hasattr(native, "ObjectAnalyser")])
"""

    assert run(blender, script, tmp_path).results["loaded"] == [True, True]
