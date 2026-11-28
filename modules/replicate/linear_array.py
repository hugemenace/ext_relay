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


from bpy.types import NodesModifier, Object

from ...common.shortcuts import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..lib.assets import add_nodes_modifier
from ..core.property_options_list import OptionsList
from ..core.base_modal_operator_modifier import ModifierKind
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_linear_array(ModifierModalOperator):
    bl_idname = "object.relay_linear_array"
    bl_label = "Linear Array"
    bl_description = describe("Add a linear array modifier to the selected object")

    recall_modifier_type = "NODES"
    MODIFIER_KIND = ModifierKind.NODES
    NODE_GROUP = "Relay.LinearArray"
    RECALL_NOUN = "linear array"
    CREATE_NOUN = "a linear array modifier"

    overlay_properties = {
        "distance": Numeric("Distance", 1.0, step=0.1, fine_step=0.05, unit="LENGTH"),
        "count": Numeric("Count", 2, step=1, fine_step=1, min=1, mouse_stepped=True, integer=True),
        "axis": OptionsList("Axis", {"X": 0, "Y": 1, "Z": 2}),
        "distance_type": OptionsList("Distance Type", {"Length": 0, "Offset": 1}, default=1),
        "symmetrical": Toggle("Symmetrical", False, description="Mirror the array across the origin"),
    }

    DEFAULT_ACTIVE_PROPERTY = "distance"

    MODIFIER_FIELDS = {
        "axis": "Axis",
        "distance_type": "Distance Type",
        "distance": "Distance",
        "count": "Count",
        "symmetrical": "Symmetrical",
    }

    def _create_modifier(self, obj: Object) -> NodesModifier:
        return add_nodes_modifier(obj, self.NODE_GROUP)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_linear_array)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_linear_array)
