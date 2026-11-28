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
from collections.abc import Callable


Formatter = Callable[[Any], str]
StepHook = Callable[[Any, int, float | None, float | None, bool], Any]


def format_noop(value: Any) -> str:
    return str(value)


def format_numeric(suffix: str = "", precision: int = 2) -> Formatter:
    return lambda value: f"{value:.{precision}f}{suffix}"


def format_toggle(value: Any) -> str:
    return "On" if value else "Off"


def step_hook_noop(value: Any, direction: int, step: float | None, fine_step: float | None, fine: bool) -> Any:
    return value


def step_hook_numeric(
    value: float,
    direction: int,
    step: float | None,
    fine_step: float | None,
    fine: bool,
) -> float:
    return value + direction * ((fine_step if fine else step) or 0.0)


def step_hook_toggle(
    value: bool,
    direction: int,
    step: float | None,
    fine_step: float | None,
    fine: bool,
) -> bool:
    return not value


def step_hook_options_list(
    value: int,
    direction: int,
    step: float | None,
    fine_step: float | None,
    fine: bool,
) -> int:
    return value + direction


def step_hook_prefer_even(
    value: int,
    direction: int,
    step: float | None,
    fine_step: float | None,
    fine: bool,
) -> int:
    if fine:
        return value + direction * int(fine_step or 1)

    if value % 2 != 0:
        return value + direction

    return value + direction * int(step or 1)
