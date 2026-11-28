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


from typing import cast
from mathutils import Quaternion, Vector
from bpy.types import Context, Event, SpaceView3D

from ..config import modal as modal_config
from .base_modal_operator_protocol import MixinBase
from .base_modal_operator_helpers import event_matches


# Navigation is turned on and off with the backtick key. While it is on, a middle mouse
# drag orbits the view, with Shift to pan and Ctrl to zoom, as in Blender's own defaults.
class NavigationMixin(MixinBase):
    def _init_navigation(self, context: Context, event: Event) -> None:
        space = cast(SpaceView3D, self.draw_area.spaces.active)
        assert space.region_3d is not None

        assert context.preferences is not None and context.region is not None

        self.orbit_sensitivity = context.preferences.inputs.view_rotate_sensitivity_turntable
        self.navigation_active = False
        self.navigation_dragging = False
        self.navigation_mode = None
        self.navigation_previous_x = event.mouse_x
        self.navigation_previous_y = event.mouse_y
        self.navigation_region = context.region
        self.navigation_region_3d = space.region_3d

    # The drag mode is chosen when the middle mouse button is pressed and kept until it
    # is released, so letting go of Shift or Ctrl during a drag does not change the mode.
    def _resolve_navigation_mode(self, event: Event) -> str:
        if event.shift:
            return "PAN"

        if event.ctrl:
            return "ZOOM"

        return "ORBIT"

    def _handle_navigation_toggle(self, event: Event) -> bool:
        if event_matches(event, modal_config.NAVIGATION_TOGGLE_KEYS):
            self.navigation_active = not self.navigation_active
            self.navigation_dragging = False
            self.navigation_mode = None

            return True

        return False

    def _handle_navigation(self, event: Event) -> bool:
        if event.type == "WHEELUPMOUSE" and event.value == "PRESS":
            self._apply_zoom(modal_config.WHEEL_ZOOM_STEP)

            return True

        if event.type == "WHEELDOWNMOUSE" and event.value == "PRESS":
            self._apply_zoom(-modal_config.WHEEL_ZOOM_STEP)

            return True

        if event.type == "MIDDLEMOUSE" and event.value == "PRESS":
            self.navigation_dragging = True
            self.navigation_mode = self._resolve_navigation_mode(event)
            self.navigation_previous_x = event.mouse_x
            self.navigation_previous_y = event.mouse_y

            return True

        if event.type == "MIDDLEMOUSE" and event.value == "RELEASE":
            self.navigation_dragging = False
            self.navigation_mode = None

            return True

        if self.navigation_dragging and event.type == "MOUSEMOVE":
            delta_x = event.mouse_x - self.navigation_previous_x
            delta_y = event.mouse_y - self.navigation_previous_y
            self.navigation_previous_x = event.mouse_x
            self.navigation_previous_y = event.mouse_y

            if self.navigation_mode == "PAN":
                self._apply_pan(delta_x, delta_y)
            elif self.navigation_mode == "ZOOM":
                self._apply_zoom(delta_y)
            else:
                self._apply_orbit(delta_x, delta_y)

            return True

        return False

    def _apply_orbit(self, delta_x: float, delta_y: float) -> None:
        region_3d = self.navigation_region_3d
        yaw = Quaternion((0.0, 0.0, 1.0), -delta_x * self.orbit_sensitivity)
        view_right = region_3d.view_rotation @ Vector((1.0, 0.0, 0.0))
        pitch = Quaternion(view_right, delta_y * self.orbit_sensitivity)

        region_3d.view_rotation = (yaw @ pitch @ region_3d.view_rotation).normalized()

    # Panning is scaled by `view_distance`, so it moves at the same speed on screen
    # however far the view is from its pivot, as Blender's own navigation does.
    def _apply_pan(self, delta_x: float, delta_y: float) -> None:
        region_3d = self.navigation_region_3d
        scale = region_3d.view_distance / max(self.navigation_region.height, 1)
        view_right = region_3d.view_rotation @ Vector((1.0, 0.0, 0.0))
        view_up = region_3d.view_rotation @ Vector((0.0, 1.0, 0.0))

        region_3d.view_location -= (view_right * delta_x + view_up * delta_y) * scale

    def _apply_zoom(self, delta_y: float) -> None:
        self.navigation_region_3d.view_distance *= pow(2.0, -delta_y * modal_config.ZOOM_SENSITIVITY)
