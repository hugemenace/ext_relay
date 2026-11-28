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
from ..lib.polling import SELECTED_UTILS
from ...common.objects import remove_object
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.booleans import remove_boolean_modifiers_for_util
from ...common.polling import ctx_selected_objects, poll_with_message


class OBJECT_OT_relay_remove_boolean_utility(BaseOperator):
    bl_idname = "object.relay_remove_boolean_utility"
    bl_label = "Remove Boolean Utility"
    bl_description = describe("Delete each selected util along with every boolean modifier it drives")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_UTILS)

    def execute(self, context: Context) -> OperatorResult:
        selected_objects = ctx_selected_objects(context)
        for util in selected_objects:
            remove_boolean_modifiers_for_util(context, util)
            remove_object(util)

        view_layer = context.view_layer
        assert view_layer is not None
        view_layer.objects.active = None

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_remove_boolean_utility)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_remove_boolean_utility)
