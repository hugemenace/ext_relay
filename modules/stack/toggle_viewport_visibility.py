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


import bpy

from bpy.types import Context

from ...common.shortcuts import describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import MODIFIER_STACK, ctx_selected_objects, poll_with_message


class OBJECT_OT_relay_toggle_viewport_visibility(BaseOperator):
    bl_idname = "object.relay_toggle_viewport_visibility"
    bl_label = "Toggle Viewport Visibility"
    bl_description = describe("Toggle every modifier's viewport visibility on the selected objects")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *MODIFIER_STACK)

    def execute(self, context: Context) -> OperatorResult:
        targets = ctx_selected_objects(context)

        # Every modifier on every target is switched the same way. The modifiers are only
        # hidden if all of them are visible, and if any is hidden, all of them are shown.
        show = not all(modifier.show_viewport for obj in targets for modifier in obj.modifiers)

        for obj in targets:
            for modifier in obj.modifiers:
                modifier.show_viewport = show

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_toggle_viewport_visibility)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_toggle_viewport_visibility)
