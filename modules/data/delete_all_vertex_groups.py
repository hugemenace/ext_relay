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
from ...common.vertex_groups import remove_all_vertex_groups
from ...common.polling import SINGLE_EDIT_MESH, ctx_edit_object, poll_with_message


class MESH_OT_relay_delete_all_vertex_groups(BaseOperator):
    bl_idname = "mesh.relay_delete_all_vertex_groups"
    bl_label = "Delete Vertex Groups"
    bl_description = describe("Delete every vertex group on the object")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

    def execute(self, context: Context) -> OperatorResult:
        obj = ctx_edit_object(context)
        deleted = remove_all_vertex_groups(obj)

        if not deleted:
            self.report({"WARNING"}, "No vertex groups to delete")

            return {"CANCELLED"}

        self.report({"INFO"}, f"Deleted {deleted} vertex group(s)")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(MESH_OT_relay_delete_all_vertex_groups)


def unregister() -> None:
    bpy.utils.unregister_class(MESH_OT_relay_delete_all_vertex_groups)
