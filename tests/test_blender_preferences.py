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


# Each preference is changed, then a tool is driven, and the drawing or the value it gives is compared
# with the defaults. The overlay draws on the first step, so the drawing of `invoke` is enough to compare.
SCRIPT = """
import bpy
scene = relay_scenes
preferences = scenes.preferences()
results = {}

def first_drawing():
    scene.fresh_scene()
    box = scene.cube("Box")
    scenes.make_active([box])
    run = scene.drive("object.relay_mirror", [scene.CANCEL])

    return [call for handler in run.drawn[0] if isinstance(handler, list) for call in handler]

def font_sizes(calls):
    return sorted({round(call[1][1], 2) for call in calls if call[0] == "blf.size"})

def font_colors(calls):
    return [call[1][1:4] for call in calls if call[0] == "blf.color"]

def bevel(keys):
    scene.fresh_scene()
    box = scene.cube("Box")
    scenes.make_active([box])
    scene.drive("object.relay_edge_bevel", keys + [scene.FINISH])
    bevel = next(modifier for modifier in box.modifiers if modifier.type == "BEVEL")

    return [round(bevel.width, 4), bevel.segments]

default = first_drawing()
preferences.overlay_scale = 2.0
scaled = first_drawing()
preferences.overlay_scale = 1.0
results["scaled fonts"] = [font_sizes(scaled), [size * 2 for size in font_sizes(default)]]

preferences.theme_neutral = (0.25, 0.5, 0.75)
results["neutral colour used"] = [0.25, 0.5, 0.75] in font_colors(first_drawing())
results["neutral colour unused before"] = [0.25, 0.5, 0.75] in font_colors(default)

preferences.overlay_background_opacity = 0.5
backdrop = [call for call in first_drawing() if call[0].endswith("uniform_float") and call[1][0] == "rect_color"]
results["backdrop alpha"] = [round(call[1][1][3], 2) for call in backdrop]
results["backdrop alpha before"] = [
    round(call[1][1][3], 2) for call in default if call[0].endswith("uniform_float") and call[1][0] == "rect_color"
]

with scenes.view_3d():
    middle = scenes.CONTEXT.region.width // 2, scenes.CONTEXT.region.height // 2

def drag(distance, shift=False):
    end = middle[0] + distance, middle[1]

    return [("MOUSEMOVE", "NOTHING", middle, shift, True), ("MOUSEMOVE", "NOTHING", end, shift, True)]

results["fine drag"] = bevel(drag(100, shift=True))
preferences.modal_mouse_fine_sensitivity_scalar = 0.5
results["fine drag, half scalar"] = bevel(drag(100, shift=True))
results["stepped drag"] = bevel([scene.NEXT] + drag(120))
preferences.modal_mouse_step_distance = 60.0
results["stepped drag, half distance"] = bevel([scene.NEXT] + drag(120))
scenes.record("results", results)
"""


def test_each_preference_changes_what_the_tools_draw_or_do(blender: Session, tmp_path: Path) -> None:
    outcome = run(blender, SCRIPT, tmp_path)
    results = outcome.results["results"]

    assert outcome.errors == []
    assert results["scaled fonts"][0] == results["scaled fonts"][1]
    assert results["neutral colour used"] and not results["neutral colour unused before"]
    assert [results["backdrop alpha before"], results["backdrop alpha"]] == [[0.0], [0.5]]
    assert results["fine drag"] == [0.11, 1]
    assert results["fine drag, half scalar"] == [0.15, 1]
    assert results["stepped drag"] == [0.1, 2]
    assert results["stepped drag, half distance"] == [0.1, 4]
