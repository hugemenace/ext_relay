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


from typing import Any
from bpy.types import Context

from ..config import modal as modal_config
from ..preferences.modal import modal_setting
from ...common.shortcuts import assign_shortcuts
from .base_modal_operator_protocol import MixinBase


class PropertyStateMixin(MixinBase):
    def _resolved_values(self) -> dict[str, Any]:
        return {key: prop.resolved_value() for key, prop in self.properties_state.items()}

    def _visible_property_keys(self) -> list[str]:
        values = self._resolved_values()

        return [
            key for key, prop in self.properties_state.items()
            if prop.visible(values, self.active_stage)
        ]

    # Static properties only show information, so they can never be the active property.
    def _selectable_property_keys(self) -> list[str]:
        return [key for key in self._visible_property_keys() if not self.properties_state[key].is_static()]

    def _initial_active_property_key(self) -> str | None:
        return self._preferred_property_key(self._selectable_property_keys())

    # An operator can remove properties during `invoke`, including the active one, so
    # the preferred keys are checked again each time the active property is retargeted.
    def _preferred_property_key(self, selectable: list[str]) -> str | None:
        default = self.DEFAULT_ACTIVE_PROPERTY
        preferences = default if isinstance(default, (list, tuple)) else (default,)

        for key in preferences:
            if key in selectable:
                return key

        return next(iter(selectable), None)

    def _retarget_active_property(self) -> None:
        selectable = self._selectable_property_keys()

        if self.active_property_key not in selectable:
            self.active_property_key = (
                self._same_label_property_key(selectable) or self._preferred_property_key(selectable)
            )
            self.mouse_step_accumulator = 0.0

    def _same_label_property_key(self, selectable: list[str]) -> str | None:
        active = self.active_property_key

        if active is None or active not in self.properties_state:
            return None

        label = self.properties_state[active].name

        return next((key for key in selectable if self.properties_state[key].name == label), None)

    # A property that has just become visible is reset to its default, unless it is
    # marked `retain_when_hidden`. Any half-typed input for it is discarded either way.
    def _settle_visibility(self) -> None:
        visible = set(self._visible_property_keys())

        for key in visible - self.previously_visible_keys:
            self._discard_typed_input(key)

            if not self.properties_state[key].retain_when_hidden:
                self.properties_state[key].reset()

        self.previously_visible_keys = set(self._visible_property_keys())
        self._retarget_active_property()

    def _changed_property_keys(self) -> set[str]:
        return {
            key for key, value in self._resolved_values().items()
            if key not in self.previous_values or value != self.previous_values[key]
        }

    def _get_property_value(self, key: str) -> Any:
        return self.properties_state[key].resolved_value()

    def _set_property_value(self, key: str, value: Any) -> None:
        self.properties_state[key].value = value

    def _set_property_default(self, key: str, value: Any) -> None:
        self.properties_state[key].default = value
        self.properties_state[key].reset()

    def set_resolved_value(self, key: str, value: Any) -> None:
        self.properties_state[key].set_resolved_value(value)

    # Fixed shortcut letters are reserved first, so a letter taken from a label never uses one of them.
    def _shortcut_bindings(self) -> dict[str, str]:
        properties = [
            (key, self.properties_state[key])
            for key in self._visible_property_keys()
            if self.properties_state[key].supports_shortcut()
        ]

        fixed = {key: prop.shortcut for key, prop in properties if prop.shortcut is not None}
        labels = [(key, prop.name) for key, prop in properties if prop.shortcut is None]
        reserved = set(modal_config.SHORTCUT_RESERVED_LETTERS) | set(fixed.values())
        shortcuts = assign_shortcuts(labels, reserved=reserved)

        return {letter: key for key, letter in (shortcuts | fixed).items()}

    # An action has no value to step, so its shortcut runs `_on_action`
    # instead. Any other property is stepped forward once.
    def _trigger_shortcut(self, context: Context, key: str) -> None:
        if self.properties_state[key].is_action():
            self._on_action(context, key)

            return

        self.properties_state[key].adjust(1, False)

    def _cycle_active_property(self, step: int) -> None:
        keys = self._selectable_property_keys()

        if keys and self.active_property_key in keys:
            index = (keys.index(self.active_property_key) + step) % len(keys)
            self.active_property_key = keys[index]
            self.mouse_step_accumulator = 0.0

    def _adjust_active_property(self, direction: int, fine: bool) -> None:
        if self.active_property_key is not None:
            self.properties_state[self.active_property_key].adjust(direction, fine)

    def _adjust_active_property_by_mouse(self, delta_x: float, fine: bool) -> None:
        if self.active_property_key is None:
            return

        active_property = self.properties_state[self.active_property_key]

        if not active_property.mouse_adjust_supported():
            return

        if active_property.mouse_stepped:
            step_distance = modal_setting(modal_config.MOUSE_STEP_DISTANCE)
            self.mouse_step_accumulator += delta_x

            while self.mouse_step_accumulator >= step_distance:
                self.mouse_step_accumulator -= step_distance
                active_property.adjust(1, fine)

            while self.mouse_step_accumulator <= -step_distance:
                self.mouse_step_accumulator += step_distance
                active_property.adjust(-1, fine)
        else:
            sensitivity = modal_setting(modal_config.MOUSE_BASE_SENSITIVITY)
            sensitivity *= modal_setting(modal_config.MOUSE_FINE_SENSITIVITY_SCALAR) if fine else 1.0
            active_property.apply_continuous(delta_x * sensitivity)

    def _reset_active_property(self) -> None:
        if self.active_property_key is not None:
            self.properties_state[self.active_property_key].reset()

    def _mouse_adjusting_active_property(self) -> bool:
        if self.active_property_key is None:
            return False

        return self.mouse_drag_active and self.properties_state[self.active_property_key].mouse_adjust_supported()
