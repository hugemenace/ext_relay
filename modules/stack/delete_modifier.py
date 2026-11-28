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

from typing import Any
from bpy.props import StringProperty
from bpy.types import Context, Event

from ...common.shortcuts import Key, describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.modifiers import remove_modifier
from ...common.polling import (
    ctx_active_object, ctx_has_strict_single_selected_object, ctx_is_object_mode, poll_with_message,
)


class OBJECT_OT_relay_delete_modifier(BaseOperator):
    bl_idname = "object.relay_delete_modifier"
    bl_label = "Delete Modifier"
    bl_description = describe("Delete a modifier on the selected object")

    modifier_name: StringProperty(options={"HIDDEN"})

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if not properties.modifier_name:
            return cls.bl_description

        return describe(
            "This modifier can't be recalled",
            ((Key.CTRL, "Delete this modifier"),),
        )

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(
            cls, context,
            (ctx_is_object_mode, "Only available in object mode"),
            (ctx_has_strict_single_selected_object, "Select a single object"),
        )

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if not event.ctrl:
            self.report({"INFO"}, "This modifier can't be recalled (hold Ctrl to delete)")

            return {"CANCELLED"}

        return self.execute(context)

    def execute(self, context: Context) -> OperatorResult:
        modifier = ctx_active_object(context).modifiers.get(self.modifier_name)

        if modifier is None:
            return {"CANCELLED"}

        name = modifier.name

        remove_modifier(modifier)

        self.report({"INFO"}, f"Deleted the modifier: {name}")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_delete_modifier)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_delete_modifier)
