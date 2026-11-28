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


from math import radians
from collections.abc import Sequence
from bpy.types import Event, Object, Context, Modifier

from ...common.shortcuts import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..lib.assets import add_nodes_modifier
from ...common.modifiers import pin_modifier
from ..lib.shading import has_smooth_by_angle
from ...common.operators import OperatorResult
from ...common.polling import ctx_selected_objects
from ..config import node_groups as node_groups_config
from ..core.base_modal_operator_modifier import ModifierKind
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_smooth_by_angle(ModifierModalOperator):
    bl_idname = "object.relay_smooth_by_angle"
    bl_label = "Smooth By Angle"
    bl_description = describe("Add a smooth by angle modifier to the selected object")

    recall_modifier_type = "NODES"
    MODIFIER_KIND = ModifierKind.NODES
    NODE_GROUP = node_groups_config.SMOOTH_BY_ANGLE
    RECALL_NOUN = "smooth by angle"
    CREATE_NOUN = "a smooth by angle modifier"

    overlay_properties = {
        "angle": Numeric(
            "Angle", radians(30.0),
            step=radians(15.0), fine_step=radians(1.0), min=0.0, max=radians(180.0), unit="ANGLE",
        ),
        "ignore_sharpness": Toggle(
            "Ignore Sharpness", True,
            description="Smooth across edges already marked sharp",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "angle"

    MODIFIER_FIELDS = {
        "angle": "Angle",
        "ignore_sharpness": "Ignore Sharpness",
    }

    # A second smooth by angle modifier has no use, so only the selected meshes without
    # one get one. A recall edits a modifier that already exists, so it is not stopped.
    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if not self.recall_mode and not self._modifier_targets(context):
            self.report({"INFO"}, "The selected objects already carry a smooth by angle modifier")

            return {"CANCELLED"}

        return super().invoke(context, event)

    def _modifier_targets(self, context: Context) -> Sequence[Object]:
        return [obj for obj in ctx_selected_objects(context) if not has_smooth_by_angle(obj)]

    def _create_modifier(self, obj: Object) -> Modifier:
        return pin_modifier(add_nodes_modifier(obj, self.NODE_GROUP))


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_smooth_by_angle)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_smooth_by_angle)
