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

from ...common import units
from .property import Property, Stages, VisibleWhen
from ..config import typed_input as typed_input_config
from .property_helpers import Formatter, StepHook, format_numeric, step_hook_numeric


class Numeric(Property):
    def __init__(
        self, name: str, default: float,
        step: float = 0.1,
        fine_step: float = 0.05,
        min: Optional[float] = None,
        max: Optional[float] = None,
        wrap: bool = False,
        mouse_stepped: bool = False,
        mouse_sensitivity_scalar: float = 1.0,
        integer: bool = False,
        input_scale: float = 1.0,
        unit: Optional[str] = None,
        description: Optional[str] = None,
        ui_formatter: Optional[Formatter] = None,
        step_hook: StepHook = step_hook_numeric,
        visible_when: Optional[VisibleWhen] = None,
        stage: Stages = None,
        retain_when_hidden: bool = False,
    ) -> None:
        if step <= 0:
            raise ValueError("Numeric step must be > 0")

        if fine_step <= 0:
            raise ValueError("Numeric fine_step must be > 0")

        if wrap:
            if min is None or max is None:
                raise ValueError("Wrapped Numeric requires both min and max")

            if max <= min:
                raise ValueError("Wrapped Numeric requires max > min")

        if integer and not mouse_stepped:
            raise ValueError("Integer Numeric must use mouse_stepped=True")

        if ui_formatter is None:
            ui_formatter = format_numeric(precision=0) if integer else format_numeric()

        super().__init__(
            name, default, description=description, ui_formatter=ui_formatter,
            step_hook=step_hook, visible_when=visible_when, stage=stage,
            retain_when_hidden=retain_when_hidden)

        self.step = step
        self.fine_step = fine_step
        self.min = min
        self.max = max
        self.wrap = wrap
        self.mouse_stepped = mouse_stepped
        self.mouse_sensitivity_scalar = mouse_sensitivity_scalar
        self.integer = integer
        self.input_scale = input_scale
        self.unit = unit

    def fine_step_supported(self) -> bool:
        return True

    def mouse_adjust_supported(self) -> bool:
        return True

    def typed_input_supported(self) -> bool:
        return True

    def apply_typed_input(self, text: str) -> None:
        typed = self._parse_typed_input(text)

        if typed is not None:
            self.value = self._clamp(typed)

    def _parse_typed_input(self, text: str) -> Optional[float]:
        # A lone ".", "-" or "-." is the start of a number, not a mistake, so it is read as the value
        # it is leading to. Only real errors, such as a second decimal point, are shown as invalid.
        text = typed_input_config.HALF_TYPED_COMPLETIONS.get(text, text)

        try:
            if self.unit == units.LENGTH:
                return units.parse_length(text)

            if self.unit == units.ANGLE:
                return units.parse_angle(text)

            return units.parse_number(text) * self.input_scale
        except ValueError:
            return None

    def typed_input_matches(self, text: str) -> bool:
        # Typed input only matches if the property can hold the parsed value exactly, without clamping or truncation.
        # An integer property therefore shows 1.5 as invalid, even though the overlay shows its value as 1.
        typed = self._parse_typed_input(text)

        return typed is not None and self._clamp(typed) == typed

    def _format_value(self, value: float) -> str:
        if self.unit == units.LENGTH:
            return units.format_length(value)

        if self.unit == units.ANGLE:
            return units.format_angle(value)

        return self.ui_formatter(value)

    def formatted(self) -> str:
        return self._format_value(self.value)

    def adjust(self, direction: int, fine: bool) -> None:
        self.value = self._clamp(self.step_hook(self.value, direction, self.step, self.fine_step, fine))

    def apply_continuous(self, delta: float) -> None:
        self.value = self._clamp(self.value + delta * self.mouse_sensitivity_scalar)

    def _clamp(self, value: float) -> float:
        if self.integer:
            value = int(value)

        if self.wrap and self.min is not None and self.max is not None:
            span = self.max - self.min

            return self.min + (value - self.min) % span

        if self.min is not None and value < self.min:
            return self.min

        if self.max is not None and value > self.max:
            return self.max

        return value

    def _hint_details(self) -> list[str]:
        details = [f"Steps: ±{self._format_value(self.step)} / ±{self._format_value(self.fine_step)}"]

        if self.min is not None or self.max is not None:
            low = self._format_value(self.min) if self.min is not None else "-∞"
            high = self._format_value(self.max) if self.max is not None else "∞"

            if self.wrap:
                details.append(f"Wraps: {low} at {high}")
            else:
                details.append(f"Limit: {low} to {high}")

        return details
