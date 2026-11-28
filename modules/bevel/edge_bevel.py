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
from bpy.types import BevelModifier, Object

from .shared import BevelOperator
from ...common.shortcuts import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ...common.modifiers import add_bevel_modifier
from ..core.property_options_list import OptionsList
from ..core.property_helpers import format_numeric, step_hook_prefer_even
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_edge_bevel(BevelOperator):
    bl_idname = "object.relay_edge_bevel"
    bl_label = "Edge Bevel"
    bl_description = describe("Add an edge bevel to the selected object")

    CREATE_NOUN = "an edge bevel"

    BEVEL_AFFECT = "EDGES"
    WEIGHT_FIELD = "edge_weight"
    WEIGHT_ATTRIBUTE_DOMAIN = "EDGE"

    overlay_properties = {
        "attribute": OptionsList(
            "Attribute", {"None": None},
            description="Limit the bevel to a named edge weight attribute",
            show_options=False, shortcut="A",
        ),
        "amount": Numeric(
            "Amount", 0.1,
            step=0.1, fine_step=0.05, min=0.0, unit="LENGTH",
            visible_when=lambda values: values["width_type"] != "PERCENT",
        ),
        "amount_percent": Numeric(
            "Amount", 50.0,
            step=1.0, fine_step=0.5, min=0.0, max=100.0,
            mouse_sensitivity_scalar=10.0, ui_formatter=format_numeric("%", precision=1),
            visible_when=lambda values: values["width_type"] == "PERCENT",
        ),
        "segments": Numeric(
            "Segments", 1,
            step=2, fine_step=1, min=1,
            mouse_stepped=True, integer=True, step_hook=step_hook_prefer_even,
        ),
        "angle": Numeric(
            "Angle", radians(30.0),
            step=radians(15.0), fine_step=radians(1.0), min=0.0, max=radians(180.0), unit="ANGLE",
            visible_when=lambda values: values["attribute"] is None,
        ),
        "profile": Numeric(
            "Profile", 0.5,
            step=0.1, fine_step=0.05, min=0.0, max=1.0,
            mouse_sensitivity_scalar=0.25,
        ),
        "width_type": OptionsList(
            "Width Type",
            {"Offset": "OFFSET", "Width": "WIDTH", "Depth": "DEPTH", "Percent": "PERCENT", "Absolute": "ABSOLUTE"},
        ),
        "miter_outer": OptionsList(
            "Miter Outer",
            {"Sharp": "MITER_SHARP", "Patch": "MITER_PATCH", "Arc": "MITER_ARC"},
            default=2,
        ),
        "clamp_overlap": Toggle(
            "Clamp Overlap", True,
            description="Prevent the bevel from overlapping itself",
        ),
        "loop_slide": Toggle(
            "Loop Slide", True,
            description="Prefer sliding along edges to keep even widths",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = ["amount", "amount_percent"]

    MODIFIER_FIELDS = {
        "amount": "width",
        "amount_percent": "width",
        "segments": "segments",
        "angle": "angle_limit",
        "profile": "profile",
        "width_type": "offset_type",
        "miter_outer": "miter_outer",
        "clamp_overlap": "use_clamp_overlap",
        "loop_slide": "loop_slide",
    }

    def _create_modifier(self, obj: Object) -> BevelModifier:
        return add_bevel_modifier(obj)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_edge_bevel)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_edge_bevel)
