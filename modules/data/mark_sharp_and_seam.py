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
from ...common.meshes import mark_selected_edges_sharp_and_seam
from ...common.polling import SINGLE_EDIT_MESH, ctx_edit_object, poll_with_message


class MESH_OT_relay_mark_sharp_and_seam(BaseOperator):
    bl_idname = "mesh.relay_mark_sharp_and_seam"
    bl_label = "Mark Sharp & Seam"
    bl_description = describe("Mark every selected edge as sharp and as a UV seam")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

    def execute(self, context: Context) -> OperatorResult:
        if not mark_selected_edges_sharp_and_seam(ctx_edit_object(context)):
            return {"CANCELLED"}

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(MESH_OT_relay_mark_sharp_and_seam)


def unregister() -> None:
    bpy.utils.unregister_class(MESH_OT_relay_mark_sharp_and_seam)
