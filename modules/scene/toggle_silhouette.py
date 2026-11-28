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

from bpy.types import Area, Context

from ...common.shortcuts import describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import IN_VIEW_3D, poll_with_message
from ..config.scene import DEFAULT_SHADING, SILHOUETTE_KEY, SILHOUETTE_SHADING
from ...common.viewports import clear_stashed_shading, set_shading_state, shading_state, stash_shading, stashed_shading


SILHOUETTE_FIELDS = tuple(SILHOUETTE_SHADING)


class VIEW3D_OT_relay_toggle_silhouette(BaseOperator):
    bl_idname = "view3d.relay_toggle_silhouette"
    bl_label = "Toggle Silhouette"
    bl_description = describe(
        "Toggle flat black shading over the whole viewport to read the scene as a silhouette")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *IN_VIEW_3D)

    def execute(self, context: Context) -> OperatorResult:
        area = context.area
        assert area is not None

        # Whether silhouette is on is read from the viewport's own shading, so the toggle works the same way in
        # every viewport. The previous shading is stored on the screen, so it is still there after a restart.
        if self._is_silhouetted(area):
            previous = stashed_shading(area, SILHOUETTE_KEY)

            set_shading_state(area, previous or dict(DEFAULT_SHADING))
            clear_stashed_shading(area, SILHOUETTE_KEY)

            return {"FINISHED"}

        stash_shading(area, SILHOUETTE_KEY, shading_state(area, SILHOUETTE_FIELDS))
        set_shading_state(area, dict(SILHOUETTE_SHADING))

        return {"FINISHED"}

    def _is_silhouetted(self, area: Area) -> bool:
        return shading_state(area, SILHOUETTE_FIELDS) == dict(SILHOUETTE_SHADING)


def register() -> None:
    bpy.utils.register_class(VIEW3D_OT_relay_toggle_silhouette)


def unregister() -> None:
    bpy.utils.unregister_class(VIEW3D_OT_relay_toggle_silhouette)
