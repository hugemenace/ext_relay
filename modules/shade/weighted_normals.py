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

from ..lib.operators import describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import IN_OBJECT_MODE, ctx_all_selected_of_type, ctx_selected_objects, poll_with_message
from ...common.modifiers import (
    add_weighted_normal_modifier, is_triangulate_modifier, move_modifier_to_last_before, pin_modifier,
)


class OBJECT_OT_relay_weighted_normals(BaseOperator):
    bl_idname = "object.relay_weighted_normals"
    bl_label = "Weighted Normals"
    bl_description = describe("Add a weighted normal modifier to the selected object")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(
            cls, context, *IN_OBJECT_MODE,
            (ctx_all_selected_of_type, "Select at least one mesh object"),
        )

    def execute(self, context: Context) -> OperatorResult:
        selected_objects = ctx_selected_objects(context)
        for obj in selected_objects:
            modifier = add_weighted_normal_modifier(obj)
            move_modifier_to_last_before(pin_modifier(modifier), is_triangulate_modifier)

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_weighted_normals)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_weighted_normals)
