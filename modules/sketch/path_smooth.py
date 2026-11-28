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

from ..lib.audits import MeshAudit
from ...common.shortcuts import describe
from ..core.property_numeric import Numeric
from ..lib.assets import add_nodes_modifier
from ..core.property_helpers import step_hook_prefer_even
from ..core.base_modal_operator_modifier import ModifierKind
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_path_smooth(ModifierModalOperator):
    bl_idname = "object.relay_path_smooth"
    bl_label = "Path Smooth"
    bl_description = describe("Add a path smooth modifier to the selected object")

    recall_modifier_type = "NODES"
    MODIFIER_KIND = ModifierKind.NODES
    NODE_GROUP = "Relay.PathSmooth"
    RECALL_NOUN = "path smooth"
    CREATE_NOUN = "a path smooth modifier"
    MESH_AUDITS = [MeshAudit.OVERLAPPING_VERTICES]

    overlay_properties = {
        "segments": Numeric(
            "Segments", 8,
            step=2, fine_step=1, min=1, mouse_stepped=True, integer=True,
            step_hook=step_hook_prefer_even,
        ),
        "radius": Numeric(
            "Radius", 1.0,
            step=1.0, fine_step=0.1, min=0.0, unit="LENGTH",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "radius"

    MODIFIER_FIELDS = {
        "segments": "Segments",
        "radius": "Radius",
    }

    def _create_modifier(self, obj: Object) -> NodesModifier:
        return add_nodes_modifier(obj, self.NODE_GROUP)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_path_smooth)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_path_smooth)
