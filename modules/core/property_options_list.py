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


from collections.abc import Sequence
from typing import Any, Optional, Union

from .property import Property, Stages, VisibleWhen
from .property_helpers import Formatter, StepHook, format_noop, step_hook_options_list


# The constructor calls `len()` on the options and tests them for truth before copying them, so
# a lazy iterable does not work. Options must be a dict or a sequence of label and value pairs.
Options = Union[dict[str, Any], Sequence[tuple[str, Any]]]


class OptionsList(Property):
    def __init__(
        self, name: str, options: Options,
        default: int = 0,
        description: Optional[str] = None,
        ui_formatter: Formatter = format_noop,
        step_hook: StepHook = step_hook_options_list,
        visible_when: Optional[VisibleWhen] = None,
        stage: Stages = None,
        retain_when_hidden: bool = False,
        show_options: bool = True,
        shortcut: Optional[str] = None,
    ) -> None:
        if not options:
            raise ValueError("OptionsList requires at least one option")

        if not 0 <= default < len(options):
            raise ValueError("OptionsList default index is out of range")

        super().__init__(
            name, default, description=description, ui_formatter=ui_formatter,
            step_hook=step_hook, visible_when=visible_when, stage=stage,
            retain_when_hidden=retain_when_hidden, shortcut=shortcut)

        self.options = dict(options)
        self.labels = list(self.options)
        self.values = list(self.options.values())
        self.show_options = show_options
        self.mouse_stepped = True

    def mouse_adjust_supported(self) -> bool:
        return True

    def supports_shortcut(self) -> bool:
        return True

    def set_options(self, options: Options) -> None:
        if not options:
            raise ValueError("OptionsList requires at least one option")

        # The current selection is kept by its value instead of its index, because the same index may hold a different
        # option in the new list. The default is an index, so it is clamped to the new list for a later reset.
        current = self.resolved_value()
        self.options = dict(options)
        self.labels = list(self.options)
        self.values = list(self.options.values())
        self.default = min(self.default, len(self.labels) - 1)
        self.set_resolved_value(current)

    def adjust(self, direction: int, fine: bool) -> None:
        self.value = self.step_hook(self.value, direction, None, None, fine) % len(self.labels)

    def _index_of_value(self, value: Any) -> int:
        return self.values.index(value)

    def resolved_value(self) -> Any:
        return self.values[self.value]

    def set_resolved_value(self, value: Any) -> None:
        try:
            self.value = self._index_of_value(value)
        except ValueError:
            self.value = 0

    def formatted(self) -> str:
        return self.ui_formatter(self.labels[self.value])

    def _hint_details(self) -> list[str]:
        if not self.show_options:
            return []

        return [", ".join(self.ui_formatter(label) for label in self.labels)]
