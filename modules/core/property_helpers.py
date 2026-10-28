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


from typing import Any, Optional
from collections.abc import Callable


Formatter = Callable[[Any], str]
StepHook = Callable[[Any, int, Optional[float], Optional[float], bool], Any]


def format_noop(value: Any) -> str:
    return str(value)


def format_numeric(suffix: str = "", precision: int = 2) -> Formatter:
    return lambda value: f"{value:.{precision}f}{suffix}"


def format_toggle(value: Any) -> str:
    return "On" if value else "Off"


def step_hook_noop(value: Any, direction: int, step: Optional[float], fine_step: Optional[float], fine: bool) -> Any:
    return value


def step_hook_numeric(
    value: float,
    direction: int,
    step: Optional[float],
    fine_step: Optional[float],
    fine: bool,
) -> float:
    return value + direction * ((fine_step if fine else step) or 0.0)


def step_hook_toggle(
    value: bool,
    direction: int,
    step: Optional[float],
    fine_step: Optional[float],
    fine: bool,
) -> bool:
    return not value


def step_hook_options_list(
    value: int,
    direction: int,
    step: Optional[float],
    fine_step: Optional[float],
    fine: bool,
) -> int:
    return value + direction


def step_hook_prefer_even(
    value: int,
    direction: int,
    step: Optional[float],
    fine_step: Optional[float],
    fine: bool,
) -> int:
    if fine:
        return value + direction * int(fine_step or 1)

    if value % 2 != 0:
        return value + direction

    return value + direction * int(step or 1)
