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

from bpy.types import Context, Event

from ..lib.util_objects import set_util
from ..lib.polling import SELECTED_UTILS
from ...common.shortcuts import Key, describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.booleans import remove_boolean_modifiers_for_util
from ...common.polling import ctx_selected_objects, poll_with_message
from ...common.objects import duplicate_object, unparent_keeping_transform, select_only


class OBJECT_OT_relay_disconnect_boolean_utility(BaseOperator):
    bl_idname = "object.relay_disconnect_boolean_utility"
    bl_label = "Disconnect Boolean Utility"
    bl_description = describe(
        "Detach each selected util from its booleans and restore it as a solid object",
        ((Key.SHIFT, "Disconnect duplicates, leaving the originals connected"),),
    )

    duplicate: bpy.props.BoolProperty(name="Duplicate", default=False)

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_UTILS)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self.duplicate = event.shift

        return self.execute(context)

    def execute(self, context: Context) -> OperatorResult:
        utils = ctx_selected_objects(context)
        disconnected = []

        for util in utils:
            subject = duplicate_object(util) if self.duplicate else util

            remove_boolean_modifiers_for_util(context, subject)
            unparent_keeping_transform(subject)
            set_util(subject, False)
            disconnected.append(subject)

        select_only(context, disconnected)

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_disconnect_boolean_utility)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_disconnect_boolean_utility)
