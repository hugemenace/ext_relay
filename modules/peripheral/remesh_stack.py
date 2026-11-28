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
from ...common.polling import SELECTED_MESHES, ctx_selected_objects, poll_with_message
from ...common.modifiers import (
    add_corrective_smooth_modifier, add_remesh_modifier, add_subdivision_modifier, has_modifier_sequence,
)


# Other modifiers may be added between these three later, so the check
# only requires all three in this order, not next to each other.
REMESH_STACK_TYPES = ("SUBSURF", "REMESH", "CORRECTIVE_SMOOTH")


class OBJECT_OT_relay_remesh_stack(BaseOperator):
    bl_idname = "object.relay_remesh_stack"
    bl_label = "Remesh Stack"
    bl_description = describe("Add a subdivision, remesh and corrective smooth stack to every selected object")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_MESHES)

    def execute(self, context: Context) -> OperatorResult:
        objects = ctx_selected_objects(context)
        targets = [obj for obj in objects if not has_modifier_sequence(obj, REMESH_STACK_TYPES)]

        if not targets:
            self.report({"INFO"}, "The selected objects already carry a remesh stack")

            return {"CANCELLED"}

        for obj in targets:
            add_subdivision_modifier(obj)
            add_remesh_modifier(obj)
            add_corrective_smooth_modifier(obj)

        self.report({"INFO"}, f"Added a remesh stack to {len(targets)} of {len(objects)} object(s)")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_remesh_stack)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_remesh_stack)
