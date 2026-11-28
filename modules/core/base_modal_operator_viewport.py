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
import gpu

from .base_modal_operator_protocol import MixinBase


class ViewportMixin(MixinBase):
    def _add_viewport_drawing(self) -> None:
        self.viewport_draw_handler = bpy.types.SpaceView3D.draw_handler_add(
            self._draw_viewport, (), "WINDOW", "POST_VIEW"
        )

    def _draw_viewport(self) -> None:
        context = bpy.context

        if context.window != self.draw_window or context.area != self.draw_area:
            return

        # Indicators are UI, not scene geometry, so they are drawn on top with depth testing off. Blender
        # expects the depth test to be `LESS_EQUAL` in `POST_VIEW`, so it is set back afterwards.
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")

        try:
            self._draw_viewport_content()
        finally:
            gpu.state.depth_test_set("LESS_EQUAL")
            gpu.state.blend_set("NONE")

    def _draw_viewport_content(self) -> None:
        pass

    # Any error path can call this, so the handler may never have been added or may
    # already be removed. The attribute is cleared first, so a second call does nothing.
    def _remove_viewport_drawing(self) -> None:
        handler = getattr(self, "viewport_draw_handler", None)

        if handler is not None:
            self.viewport_draw_handler = None
            bpy.types.SpaceView3D.draw_handler_remove(handler, "WINDOW")
