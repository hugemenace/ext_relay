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

from typing import Optional
from bpy.types import Context

from . import overlay
from .base_modal_operator_protocol import MixinBase


class OverlayMixin(MixinBase):
    def _tag_redraw_viewports(self, context: Optional[Context] = None) -> None:
        if context is not None and context.area is not None and context.area.type == "VIEW_3D":
            context.area.tag_redraw()

            return

        window_manager = bpy.context.window_manager
        assert window_manager is not None

        for window in window_manager.windows:
            for area in window.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()

    def _overlay_status(self) -> overlay.Status:
        mode = overlay.Mode.RECALL if self.recall_mode else overlay.Mode.CREATE
        recall_name = self._recall_status_name() if self.recall_mode else None

        return overlay.Status(mode, recall_name, self.navigation_active, self.SUPPORTS_RECALL)

    def _recall_status_name(self) -> Optional[str]:
        return self.recall_modifier.name if self.recall_modifier is not None else None

    def _stage_views(self) -> list[overlay.StageView]:
        return [
            overlay.StageView(label, key == self.active_stage)
            for key, label in self.STAGES.items()
        ]

    def _property_views(self) -> list[overlay.PropertyView]:
        shortcut_letters = {key: letter for letter, key in self._shortcut_bindings().items()}
        views = []

        for key in self._visible_property_keys():
            prop = self.properties_state[key]
            active = key == self.active_property_key
            typed = self.typed_inputs.get(key)
            mouse_adjusting = active and self._mouse_adjusting_active_property()

            views.append(overlay.PropertyView(
                name=prop.name,
                value=prop.formatted(),
                active=active,
                invalid=typed is not None and not prop.typed_input_matches(typed.text),
                mouse_adjusting=mouse_adjusting,
                fine=self.fine_step_enabled and prop.fine_step_supported() and typed is None,
                typed_display=typed.display() if typed is not None else None,
                shortcut_letter=shortcut_letters.get(key),
                hint=prop.hint_text(),
                static=prop.is_static(),
                valueless=not prop.has_value(),
            ))

        return views

    def _draw_overlay(self) -> None:
        context = bpy.context

        if context.window != self.draw_window or context.area != self.draw_area:
            return

        rendered = overlay.render(
            self.bl_label, self._overlay_status(), self._stage_views(), self._property_views(),
            self._mesh_audit_warnings())

        assert context.area is not None and context.region is not None
        overlay.draw(context.area, context.region, rendered)

    # Any error path can call this, so the handler may never have been added or may
    # already be removed. The attribute is cleared first, so a second call does nothing.
    def _remove_overlay(self, context: Context) -> None:
        handler = getattr(self, "draw_handler", None)

        if handler is not None:
            self.draw_handler = None
            bpy.types.SpaceView3D.draw_handler_remove(handler, "WINDOW")

        self._tag_redraw_viewports(context)
