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
from ...common.objects import select_only
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import IN_OBJECT_MODE, poll_with_message
from ..lib.util_objects import get_view_layer_utils, get_selected_object_utils, set_util_hidden


class OBJECT_OT_relay_capture_utils(BaseOperator):
    bl_idname = "object.relay_capture_utils"
    bl_label = "Capture Utils"
    bl_description = describe("Reveal and select every util object in the view layer, deselecting everything else")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_OBJECT_MODE)

    def execute(self, context: Context) -> OperatorResult:
        utils = get_selected_object_utils(context) if context.selected_objects else get_view_layer_utils(context)

        if not utils:
            return {"CANCELLED"}

        for util in utils:
            set_util_hidden(util, False)

        select_only(context, utils)

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_capture_utils)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_capture_utils)
