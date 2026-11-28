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


import re

from bpy.types import Modifier
from collections.abc import Iterator
from typing import Any, NamedTuple, Protocol, TypeGuard

from .operator_registry import OperatorRow, operator_class, registered_operators


BLENDER_SUFFIX = re.compile(r"\.\d{3}$")


# The recall menu draws every entry with the same icon, so an entry does not store
# one. Its properties run the operator on this modifier instead of creating a new one.
class RecallEntry(NamedTuple):
    idname: str
    label: str
    properties: dict[str, Any]


# Recall works with operator classes from the registry and with running
# operator instances, so this protocol declares the members that both have.
class Recallable(Protocol):
    bl_idname: str

    @property
    def recall_modifier_type(self) -> str | None: ...

    @classmethod
    def can_be_recalled(cls, modifier: Modifier, properties: dict[str, Any]) -> bool: ...


def recall_label(modifier_name: str, label: str) -> str:
    base_name = BLENDER_SUFFIX.sub("", modifier_name)

    if label.replace(" ", "").casefold() in base_name.replace(" ", "").casefold():
        return modifier_name

    return f"{modifier_name} ({label})"


def is_recallable(operator: type | None) -> TypeGuard[Recallable]:
    return operator is not None and getattr(operator, "recall_modifier_type", None) is not None


def operator_matches_modifier(operator: Recallable, modifier: Modifier, properties: dict[str, Any]) -> bool:
    if modifier.type != operator.recall_modifier_type:
        return False

    return operator.can_be_recalled(modifier, properties)


def recallable_operators() -> Iterator[tuple[Recallable, OperatorRow]]:
    for row in registered_operators():
        operator = operator_class(row.idname)

        if is_recallable(operator):
            yield operator, row


def recall_entries_for(modifier: Modifier) -> list[RecallEntry]:
    entries = []

    for operator, row in recallable_operators():
        if not operator_matches_modifier(operator, modifier, row.properties):
            continue

        properties = {**row.properties, "recall_mode": True, "modifier_name": modifier.name}
        entries.append(RecallEntry(operator.bl_idname, recall_label(modifier.name, row.label), properties))

    return entries
