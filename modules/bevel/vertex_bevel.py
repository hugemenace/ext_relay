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


from bpy.types import BevelModifier, Object

from .shared import BevelOperator
from ...common.shortcuts import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..core.property_options_list import OptionsList
from ..core.property_helpers import format_numeric, step_hook_prefer_even
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator
from ...common.modifiers import add_vertex_bevel_modifier, after_last_modifier, is_vertex_bevel_modifier, stack_start


# Blender ignores the angle limit, the miter settings and loop slide
# when beveling vertices, so this operator does not offer them.
class OBJECT_OT_relay_vertex_bevel(BevelOperator):
    bl_idname = "object.relay_vertex_bevel"
    bl_label = "Vertex Bevel"
    bl_description = describe("Add a vertex bevel to the selected object")

    CREATE_NOUN = "a vertex bevel"

    BEVEL_AFFECT = "VERTICES"
    WEIGHT_FIELD = "vertex_weight"
    WEIGHT_ATTRIBUTE_DOMAIN = "POINT"
    VERTEX_GROUP_LIMIT = True

    overlay_properties = {
        "attribute": OptionsList(
            "Anchor", {"None": None},
            description="Limit the bevel to a named vertex weight attribute or vertex group",
            show_options=False, shortcut="A",
        ),
        "amount": Numeric(
            "Amount", 0.1,
            step=0.1, fine_step=0.05, min=0.0, unit="LENGTH",
            visible_when=lambda values: values["width_type"] != "PERCENT",
        ),
        "amount_percent": Numeric(
            "Amount", 25.0,
            step=1.0, fine_step=0.5, min=0.0, max=100.0,
            mouse_sensitivity_scalar=10.0, ui_formatter=format_numeric("%", precision=1),
            visible_when=lambda values: values["width_type"] == "PERCENT",
        ),
        "segments": Numeric(
            "Segments", 1,
            step=2, fine_step=1, min=1,
            mouse_stepped=True, integer=True, step_hook=step_hook_prefer_even,
        ),
        "profile": Numeric(
            "Profile", 0.5,
            step=0.1, fine_step=0.05, min=0.0, max=1.0,
            mouse_sensitivity_scalar=0.25,
        ),
        "width_type": OptionsList(
            "Width Type",
            {"Offset": "OFFSET", "Width": "WIDTH", "Depth": "DEPTH", "Percent": "PERCENT", "Absolute": "ABSOLUTE"},
            default=3,
        ),
        "clamp_overlap": Toggle(
            "Clamp Overlap", True,
            description="Prevent the bevel from overlapping itself",
        ),
        "smart_placement": Toggle(
            "Smart Placement", True,
            description="Place the bevel at the start of the stack, after any existing vertex bevels",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = ["amount", "amount_percent"]

    MODIFIER_FIELDS = {
        "amount": "width",
        "amount_percent": "width",
        "segments": "segments",
        "profile": "profile",
        "width_type": "offset_type",
        "clamp_overlap": "use_clamp_overlap",
    }

    SMART_PLACEMENT_RULES = (after_last_modifier(is_vertex_bevel_modifier), stack_start)

    def _create_modifier(self, obj: Object) -> BevelModifier:
        return add_vertex_bevel_modifier(obj)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_vertex_bevel)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_vertex_bevel)
