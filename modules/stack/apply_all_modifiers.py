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


import re
import bpy

from typing import cast
from bpy.props import BoolProperty
from bpy.types import Context, Event, Modifier, NodesModifier, Object

from ...common.shortcuts import Key, describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.objects import make_data_single_user
from ...common.polling import MODIFIER_STACK, ctx_selected_objects, poll_with_message


# A soft apply applies every modifier except these, which are usually worth keeping. Smooth by
# Angle is a node group, so it is matched by name instead of type, ignoring case and spaces.
SOFT_APPLY_PRESERVED_TYPES = frozenset({"SUBSURF", "WEIGHTED_NORMAL"})
SMOOTH_BY_ANGLE_NAME = "smoothbyangle"


class OBJECT_OT_relay_apply_all_modifiers(BaseOperator):
    bl_idname = "object.relay_apply_all_modifiers"
    bl_label = "Apply All Modifiers"
    bl_description = describe(
        "Apply all modifiers except SubD, Smoothing, or Weighted Normals",
        ((Key.SHIFT, "Apply all modifiers with no exceptions"),),
    )

    hard_apply: BoolProperty()

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *MODIFIER_STACK)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        self.hard_apply = event.shift

        return self.execute(context)

    def execute(self, context: Context) -> OperatorResult:
        for target in ctx_selected_objects(context):
            self._apply_to(target)

        return {"FINISHED"}

    def _apply_to(self, target: Object) -> None:
        if any(self._will_be_applied(modifier) for modifier in target.modifiers):
            make_data_single_user(target)

        # Blender's apply operator applies a modifier of the context's object, so each target
        # is set as that object in turn, and its whole stack is applied before the next target.
        with bpy.context.temp_override(object=target):
            for modifier in list(target.modifiers):
                if not self.hard_apply and self._survives_soft_apply(modifier):
                    continue

                # A modifier that is hidden in the viewport cannot be applied
                # and has no effect on the mesh, so it is removed instead.
                if not modifier.show_viewport:
                    target.modifiers.remove(modifier)
                    continue

                # Blender also refuses to apply a modifier that it has disabled
                # because it has no effect, so that modifier is removed too.
                try:
                    bpy.ops.object.modifier_apply(modifier=modifier.name)
                except RuntimeError:
                    target.modifiers.remove(modifier)

    def _will_be_applied(self, modifier: Modifier) -> bool:
        if not self.hard_apply and self._survives_soft_apply(modifier):
            return False

        return modifier.show_viewport

    def _is_smooth_by_angle_modifier(self, modifier: Modifier) -> bool:
        if modifier.type != "NODES":
            return False

        node_group = cast(NodesModifier, modifier).node_group

        if node_group is None:
            return False

        normalized_name = re.sub(r"[^a-z0-9]", "", node_group.name.lower())

        return SMOOTH_BY_ANGLE_NAME in normalized_name

    def _survives_soft_apply(self, modifier: Modifier) -> bool:
        return modifier.type in SOFT_APPLY_PRESERVED_TYPES or self._is_smooth_by_angle_modifier(modifier)


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_apply_all_modifiers)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_apply_all_modifiers)
