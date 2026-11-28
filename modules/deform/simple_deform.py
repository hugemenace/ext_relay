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
from bpy.types import Object, SimpleDeformModifier

from ...common.shortcuts import describe
from ..core.property_numeric import Numeric
from ..core.property_options_list import OptionsList
from ...common.modifiers import add_simple_deform_modifier
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


ANGLE_METHODS = {"TWIST", "BEND"}


class OBJECT_OT_relay_simple_deform(ModifierModalOperator):
    bl_idname = "object.relay_simple_deform"
    bl_label = "Simple Deform"
    bl_description = describe("Add a simple deform modifier to the selected object")

    recall_modifier_type = "SIMPLE_DEFORM"
    RECALL_NOUN = "simple deform"
    CREATE_NOUN = "a simple deform modifier"

    overlay_properties = {
        "method": OptionsList("Method", {"Twist": "TWIST", "Bend": "BEND", "Taper": "TAPER", "Stretch": "STRETCH"}),
        "angle": Numeric(
            "Angle", radians(45.0),
            step=radians(15.0), fine_step=radians(1.0), min=radians(-360.0), max=radians(360.0), unit="ANGLE",
            visible_when=lambda values: values["method"] in ANGLE_METHODS,
        ),
        "factor": Numeric(
            "Factor", 1.0,
            step=1.0, fine_step=0.5, min=-10.0, max=10.0,
            visible_when=lambda values: values["method"] not in ANGLE_METHODS,
        ),
        "axis": OptionsList(
            "Axis", {"X": "X", "Y": "Y", "Z": "Z"},
            description="The axis of deformation",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = ["angle", "factor"]

    MODIFIER_FIELDS = {
        "method": "deform_method",
        "angle": "angle",
        "factor": "factor",
        "axis": "deform_axis",
    }

    def _create_modifier(self, obj: Object) -> SimpleDeformModifier:
        return add_simple_deform_modifier(obj)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_simple_deform)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_simple_deform)
