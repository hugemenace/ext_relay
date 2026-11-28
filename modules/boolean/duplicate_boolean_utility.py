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


import bpy

from bpy.types import Context

from ..lib.util_objects import set_util
from ...common.shortcuts import describe
from ..lib.polling import SELECTED_UTILS
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import poll_with_message
from ...common.booleans import boolean_targets, duplicate_boolean_modifier
from ...common.objects import duplicate_object, parent_keeping_transform, select_only


class OBJECT_OT_relay_duplicate_boolean_utility(BaseOperator):
    bl_idname = "object.relay_duplicate_boolean_utility"
    bl_label = "Duplicate Boolean Utility"
    bl_description = describe("Duplicate each selected util and add it as a new boolean on every object it affects")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_UTILS)

    def execute(self, context: Context) -> OperatorResult:
        utils = context.selected_objects
        assert utils is not None

        duplicates = []

        for util in utils:
            targets = boolean_targets(context, util)

            if not targets:
                continue

            duplicate = duplicate_object(util)
            set_util(duplicate)
            duplicates.append(duplicate)

            for target, source in targets:
                duplicate_boolean_modifier(target, source, duplicate)

                if util.parent is target:
                    parent_keeping_transform(duplicate, target)

        select_only(context, duplicates)

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_duplicate_boolean_utility)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_duplicate_boolean_utility)
