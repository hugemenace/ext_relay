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


from bpy.types import Object, WeldModifier

from ...common.shortcuts import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..core.property_options_list import OptionsList
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ...common.modifiers import add_weld_modifier, after_last_modifier, is_bevel_modifier
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_weld(ModifierModalOperator):
    bl_idname = "object.relay_weld"
    bl_label = "Weld"
    bl_description = describe("Add a weld modifier to the selected object")

    recall_modifier_type = "WELD"
    RECALL_NOUN = "weld"
    CREATE_NOUN = "a weld modifier"

    overlay_properties = {
        "distance": Numeric("Distance", 0.1, step=0.1, fine_step=0.05, min=0.0, unit="LENGTH"),
        "mode": OptionsList("Mode", {"All": "ALL", "Connected": "CONNECTED"}),
        "smart_placement": Toggle(
            "Smart Placement", True,
            description="Place the weld directly after the last bevel in the stack",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "distance"

    MODIFIER_FIELDS = {
        "mode": "mode",
        "distance": "merge_threshold",
    }

    SMART_PLACEMENT_RULES = (after_last_modifier(is_bevel_modifier),)

    def _create_modifier(self, obj: Object) -> WeldModifier:
        return add_weld_modifier(obj)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_weld)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_weld)
