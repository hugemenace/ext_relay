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


import copy

from collections.abc import Callable
from typing import Any, Optional, Union

from .property_helpers import Formatter, StepHook, step_hook_noop


VisibleWhen = Callable[[dict[str, Any]], bool]
Stages = Optional[Union[str, list[str], tuple[str, ...]]]


class Property:
    def __init__(
        self, name: str, default: Any,
        description: Optional[str] = None,
        ui_formatter: Formatter = str,
        step_hook: StepHook = step_hook_noop,
        visible_when: Optional[VisibleWhen] = None,
        stage: Stages = None,
        retain_when_hidden: bool = False,
        shortcut: Optional[str] = None,
    ) -> None:
        self.name = name
        self.default = default
        self.description = description
        self.ui_formatter = ui_formatter
        self.step_hook = step_hook
        self.visible_when = visible_when
        self.stages = (stage,) if isinstance(stage, str) else tuple(stage or ())
        self.retain_when_hidden = retain_when_hidden
        self.shortcut = shortcut
        self.mouse_stepped = False
        self.value = default

    # Each `invoke` edits copies of the class's property declarations, so the declarations themselves never
    # change. A shallow copy keeps every field that a subclass adds, and the copy is reset to its default.
    def copy(self) -> "Property":
        duplicate = copy.copy(self)
        duplicate.reset()

        return duplicate

    def reset(self) -> None:
        self.value = self.default

    def visible(self, values: dict[str, Any], stage: Optional[str]) -> bool:
        if self.stages and stage not in self.stages:
            return False

        return self.visible_when is None or self.visible_when(values)

    def is_gated(self) -> bool:
        return self.visible_when is not None or bool(self.stages)

    def adjust(self, direction: int, fine: bool) -> None:
        self.value = self.step_hook(self.value, direction, None, None, fine)

    def apply_continuous(self, delta: float) -> None:
        pass

    def apply_typed_input(self, text: str) -> None:
        pass

    def resolved_value(self) -> Any:
        return self.value

    def set_resolved_value(self, value: Any) -> None:
        self.value = value

    def formatted(self) -> str:
        return self.ui_formatter(self.value)

    def fine_step_supported(self) -> bool:
        return False

    def mouse_adjust_supported(self) -> bool:
        return False

    def typed_input_supported(self) -> bool:
        return False

    def typed_input_matches(self, text: str) -> bool:
        return True

    def supports_shortcut(self) -> bool:
        return False

    def is_static(self) -> bool:
        return False

    def is_action(self) -> bool:
        return False

    def has_value(self) -> bool:
        return True

    def _hint_details(self) -> list[str]:
        return []

    def hint_text(self) -> str:
        details = self._hint_details()
        bracket = f"({', '.join(details)})" if details else ""

        if self.description and bracket:
            return f"{self.description} {bracket}"

        return self.description or bracket
