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

from .property import Property, Stages, VisibleWhen
from .property_helpers import Formatter, StepHook, format_toggle, step_hook_toggle


class Toggle(Property):
    def __init__(
        self, name: str, default: bool,
        description: Optional[str] = None,
        ui_formatter: Formatter = format_toggle,
        step_hook: StepHook = step_hook_toggle,
        visible_when: Optional[VisibleWhen] = None,
        stage: Stages = None,
        retain_when_hidden: bool = False,
        shortcut: Optional[str] = None,
    ) -> None:
        super().__init__(
            name, default, description=description, ui_formatter=ui_formatter,
            step_hook=step_hook, visible_when=visible_when, stage=stage,
            retain_when_hidden=retain_when_hidden, shortcut=shortcut)

        self.mouse_stepped = True

    def mouse_adjust_supported(self) -> bool:
        return True

    def supports_shortcut(self) -> bool:
        return True

    def _hint_details(self) -> list[str]:
        return [f"{self.ui_formatter(True)}, {self.ui_formatter(False)}"]
