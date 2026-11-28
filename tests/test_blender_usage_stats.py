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


# Usage stats never start in a background Blender or from a working copy, so the script lets them
# start, and replaces the send so that nothing leaves the machine. The second name sync has nothing
# to sync, so it is cancelled. Opening a menu in a background Blender crashes it, so `common.menus`,
# which the menu operator calls it from, gets a `bpy` whose `call_menu` only records the name.
SCRIPT = """
import bpy
import types
scene = relay_scenes
usage_stats = scenes.addon("common.usage_stats")
usage_stats._in_background = lambda: False
usage_stats._packaged = lambda host: True
usage_stats._send = lambda url, beacon, done: done(usage_stats.Outcome.FAILED)
usage_stats.start(scenes.addon().HOST)

opened = []
call_menu = types.SimpleNamespace(call_menu=lambda name: opened.append(name))
scenes.addon("common.menus").bpy = types.SimpleNamespace(types=bpy.types, ops=types.SimpleNamespace(wm=call_menu))

scene.fresh_scene()
box, other = scene.cube("Box"), scene.cube("Other")
box.data.name = "Shared"
scenes.make_active([box, other])

with scenes.view_3d():
    scenes.call("object.relay_name_sync")
    scenes.call("object.relay_name_sync")

scenes.call("wm.relay_call_menu", name="RELAY_MT_main")

scenes.record("opened", opened)
scenes.record("counts", usage_stats._state.counts())
scenes.record("setting", scenes.preferences().send_usage_stats)
usage_stats.stop()
"""


def test_finished_operators_and_opened_menus_are_counted(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)

    assert outcome.errors == []
    assert outcome.results["opened"] == ["RELAY_MT_main"]
    assert outcome.results["counts"] == {"object.relay_name_sync": 1, "RELAY_MT_main": 1}
    assert outcome.results["setting"] is True
