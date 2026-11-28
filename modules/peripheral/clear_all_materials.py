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
from ...common.materials import clear_object_materials
from ...common.polling import SELECTED_MESHES, ctx_selected_objects, poll_with_message


class OBJECT_OT_relay_clear_all_materials(BaseOperator):
    bl_idname = "object.relay_clear_all_materials"
    bl_label = "Clear All Materials"
    bl_description = describe("Remove every material slot from the selected objects")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_MESHES)

    def execute(self, context: Context) -> OperatorResult:
        objects = ctx_selected_objects(context)

        if not objects:
            return {"CANCELLED"}

        cleared = sum(clear_object_materials(obj) for obj in objects)

        if not cleared:
            self.report({"INFO"}, "The selected objects carry no materials")

            return {"CANCELLED"}

        self.report({"INFO"}, f"Cleared {cleared} material slot(s) from {len(objects)} object(s)")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_clear_all_materials)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_clear_all_materials)
