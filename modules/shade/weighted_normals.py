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
from ...common.polling import IN_OBJECT_MODE, ctx_all_selected_of_type, ctx_selected_objects, poll_with_message
from ...common.modifiers import (
    add_weighted_normal_modifier, has_modifier, is_triangulate_modifier, is_weighted_normal_modifier,
    move_modifier_to_last_before, pin_modifier,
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

    # A second weighted normal modifier has no use, so only the selected meshes without one get one.
    def execute(self, context: Context) -> OperatorResult:
        objects = ctx_selected_objects(context)
        targets = [obj for obj in objects if not has_modifier(obj, is_weighted_normal_modifier)]

        if not targets:
            self.report({"INFO"}, "The selected objects already carry a weighted normal modifier")

            return {"CANCELLED"}

        for obj in targets:
            modifier = add_weighted_normal_modifier(obj)
            move_modifier_to_last_before(pin_modifier(modifier), is_triangulate_modifier)

        self.report({"INFO"}, f"Added a weighted normal modifier to {len(targets)} of {len(objects)} object(s)")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_weighted_normals)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_weighted_normals)
