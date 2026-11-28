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
from bpy.types import DecimateModifier, Object

from ...common.shortcuts import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator
from ...common.modifiers import add_decimate_modifier, after_last_modifier, is_weld_modifier


class OBJECT_OT_relay_planar_decimate(ModifierModalOperator):
    bl_idname = "object.relay_planar_decimate"
    bl_label = "Planar Decimate"
    bl_description = describe("Add a planar decimate modifier to the selected object")

    recall_modifier_type = "DECIMATE"
    RECALL_NOUN = "planar decimate"
    CREATE_NOUN = "a planar decimate modifier"

    overlay_properties = {
        "angle": Numeric(
            "Angle Limit", radians(1.0),
            step=radians(5.0), fine_step=radians(1.0), min=0.0, max=radians(180.0), unit="ANGLE",
        ),
        "smart_placement": Toggle(
            "Smart Placement", True,
            description="Place the planar decimate directly after the last weld in the stack",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "angle"

    MODIFIER_FIELDS = {
        "angle": "angle_limit",
    }

    SMART_PLACEMENT_RULES = (after_last_modifier(is_weld_modifier),)

    def _create_modifier(self, obj: Object) -> DecimateModifier:
        return add_decimate_modifier(obj)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_planar_decimate)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_planar_decimate)
