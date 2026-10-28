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


from math import radians
from bpy.types import Modifier, Object

from ..lib.operators import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..lib.assets import add_nodes_modifier
from ...common.modifiers import pin_modifier
from ..core.base_modal_operator_modifier import ModifierKind
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_smooth_by_angle(ModifierModalOperator):
    bl_idname = "object.relay_smooth_by_angle"
    bl_label = "Smooth By Angle"
    bl_description = describe("Add a smooth by angle modifier to the selected object")

    recall_modifier_type = "NODES"
    MODIFIER_KIND = ModifierKind.NODES
    NODE_GROUP = "Relay.SmoothByAngle"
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

    def _create_modifier(self, obj: Object) -> Modifier:
        return pin_modifier(add_nodes_modifier(obj, self.NODE_GROUP))


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_smooth_by_angle)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_smooth_by_angle)
