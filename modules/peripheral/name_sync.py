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

from bpy.types import Context, Object

from ...common.shortcuts import describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import SELECTED_OBJECT_DATA, ctx_selected_objects, poll_with_message


class OBJECT_OT_relay_name_sync(BaseOperator):
    bl_idname = "object.relay_name_sync"
    bl_label = "Name Sync"
    bl_description = describe("Rename the data block of every selected object to match the object itself")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_OBJECT_DATA)

    def execute(self, context: Context) -> OperatorResult:
        unsynced = self._get_unsynced_objects(context)

        if not unsynced:
            return {"CANCELLED"}

        for obj in unsynced:
            assert obj.data is not None
            obj.data.name = obj.name

        self.report({"INFO"}, f"Synced the data names of {len(unsynced)} object(s)")

        return {"FINISHED"}

    # Mesh data shared by several objects can only have one name, so it is named after whichever
    # object is synced last. Linked data is left out, because its name cannot be changed. Blender
    # raises if it is set. The stubs type `library` as never `None`, but it is `None` for local data.
    def _get_unsynced_objects(self, context: Context) -> list[Object]:
        return [
            obj for obj in ctx_selected_objects(context)
            if obj.data is not None
            and obj.data.name != obj.name
            and obj.data.library is None  # pyright: ignore[reportUnnecessaryComparison]
        ]


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_name_sync)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_name_sync)
