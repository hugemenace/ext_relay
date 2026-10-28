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


import bpy

from bpy.types import Context

from ...common import usage_stats
from ..lib.operators import describe
from ...common.operators import OperatorResult


class WM_OT_relay_call_menu(bpy.types.Operator):
    bl_options = {"INTERNAL"}
    bl_idname = "wm.relay_call_menu"
    bl_label = "Open Relay Menu"
    bl_description = describe("Open the named Relay menu")

    # This operator only opens a menu, so the menu is counted instead of the operator, to show which menu was used.
    count_usage = False

    name: bpy.props.StringProperty(name="Name")

    def execute(self, context: Context) -> OperatorResult:
        bpy.ops.wm.call_menu(name=self.name)
        usage_stats.count_menu(self.name)

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(WM_OT_relay_call_menu)


def unregister() -> None:
    bpy.utils.unregister_class(WM_OT_relay_call_menu)
