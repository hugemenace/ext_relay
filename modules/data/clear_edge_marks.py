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
from ...common.meshes import clear_edge_marks
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import SINGLE_EDIT_MESH, ctx_edit_object, poll_with_message


class MESH_OT_relay_clear_edge_marks(BaseOperator):
    bl_idname = "mesh.relay_clear_edge_marks"
    bl_label = "Clear All Edge Marks"
    bl_description = describe("Clear the sharp, seam, crease and bevel weight marks from every edge")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

    def execute(self, context: Context) -> OperatorResult:
        cleared = clear_edge_marks(ctx_edit_object(context))

        if not cleared:
            self.report({"WARNING"}, "No edge marks to clear")

            return {"CANCELLED"}

        self.report({"INFO"}, f"Cleared the marks on {cleared} edge(s)")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(MESH_OT_relay_clear_edge_marks)


def unregister() -> None:
    bpy.utils.unregister_class(MESH_OT_relay_clear_edge_marks)
