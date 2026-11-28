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
from ...common.objects import remove_object
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ..lib.util_objects import get_isolated_utils
from ...common.polling import IN_OBJECT_MODE, poll_with_message


class OBJECT_OT_relay_remove_isolated_utils(BaseOperator):
    bl_idname = "object.relay_remove_isolated_utils"
    bl_label = "Remove Isolated Utils"
    bl_description = describe("Remove every unused util in the current scene")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_OBJECT_MODE)

    def execute(self, context: Context) -> OperatorResult:
        isolated = get_isolated_utils(context)

        if not isolated:
            return {"CANCELLED"}

        for util in isolated:
            remove_object(util)

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_remove_isolated_utils)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_remove_isolated_utils)
