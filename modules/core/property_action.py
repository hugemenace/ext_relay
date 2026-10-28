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

from .property_helpers import format_noop
from .property import Property, Stages, VisibleWhen


# An action has no value. Its shortcut runs the operator's `_on_action` instead, so the action is
# drawn as a title with its shortcut and description, and focus, stepping and typed input skip it.
class Action(Property):
    def __init__(
        self, name: str,
        description: Optional[str] = None,
        visible_when: Optional[VisibleWhen] = None,
        stage: Stages = None,
        shortcut: Optional[str] = None,
    ) -> None:
        super().__init__(
            name, None, description=description, ui_formatter=format_noop,
            visible_when=visible_when, stage=stage, shortcut=shortcut)

    def formatted(self) -> str:
        return ""

    def has_value(self) -> bool:
        return False

    def is_static(self) -> bool:
        return True

    def supports_shortcut(self) -> bool:
        return True

    def is_action(self) -> bool:
        return True
