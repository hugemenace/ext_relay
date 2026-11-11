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


from typing import Optional
from bpy.types import Context, Event

from .typed_input import TypedInput
from ..config.modal import ModifierKey
from ..config import modal as modal_config
from ...common.operators import OperatorResult
from .base_modal_operator_protocol import MixinBase
from .base_modal_operator_helpers import event_matches, active_modifiers


class TypedInputMixin(MixinBase):
    def _handle_typed_input_edit(self, context: Context, event: Event) -> OperatorResult:
        if event_matches(event, modal_config.TYPED_INPUT_CLEAR_KEYS):
            self._release_typed_input()

            return self._changed(context)

        key = self.active_property_key
        assert key is not None

        if event_matches(event, modal_config.TYPED_INPUT_BACKSPACE_KEYS):
            self.typed_inputs[key].backspace()
            self._apply_or_release_typed_input()

            return self._changed(context)

        if event_matches(event, modal_config.TYPED_INPUT_DELETE_KEYS):
            self.typed_inputs[key].delete()
            self._apply_or_release_typed_input()

            return self._changed(context)

        if event_matches(event, modal_config.TYPED_INPUT_CURSOR_LEFT_KEYS):
            self.typed_inputs[key].move_left()

            return self._redraw(context)

        if event_matches(event, modal_config.TYPED_INPUT_CURSOR_RIGHT_KEYS):
            self.typed_inputs[key].move_right()

            return self._redraw(context)

        return {"RUNNING_MODAL"}

    def _active_property_supports_typed_input(self) -> bool:
        if self.active_property_key is None:
            return False

        return self.properties_state[self.active_property_key].typed_input_supported()

    def _typed_input_active(self) -> bool:
        return self.active_property_key in self.typed_inputs

    # A value can only start with a digit, ".", or "-", so a letter typed before then still runs its shortcut.
    def _typed_unit_character(self, event: Event) -> Optional[str]:
        if event.value != "PRESS" or not self._typed_input_active():
            return None

        modifiers = active_modifiers(event)

        if modifiers == ModifierKey.NONE:
            return modal_config.TYPED_INPUT_UNIT_KEYS.get(event.type)

        if modifiers == ModifierKey.SHIFT:
            return modal_config.TYPED_INPUT_SHIFTED_UNIT_KEYS.get(event.type)

        return None

    def _append_typed_input(self, character: str) -> None:
        key = self.active_property_key
        assert key is not None
        buffer = self.typed_inputs.get(key)

        if buffer is None:
            buffer = TypedInput(self._get_property_value(key))
            self.typed_inputs[key] = buffer

        buffer.insert(character)
        self.apply_typed_input()

    def apply_typed_input(self) -> None:
        key = self.active_property_key
        assert key is not None
        self.properties_state[key].apply_typed_input(self.typed_inputs[key].text)

    # If the buffer is empty, typed input ends instead of staying in
    # an invalid state, so the property goes back to normal stepping.
    def _apply_or_release_typed_input(self) -> None:
        key = self.active_property_key
        assert key is not None

        if self.typed_inputs[key].text:
            self.apply_typed_input()
        else:
            self._release_typed_input()

    # Releasing typed input discards it, so the property goes back to its value from before
    # typing began. Clearing the input and backspacing to an empty buffer both call this.
    def _release_typed_input(self) -> None:
        key = self.active_property_key
        assert key is not None
        buffer = self.typed_inputs.pop(key, None)

        if buffer is not None:
            self.set_resolved_value(key, buffer.original_value)

    def _discard_typed_input(self, key: str) -> None:
        self.typed_inputs.pop(key, None)
