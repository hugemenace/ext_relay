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
from ...common.drawing import draw_points
from ..core.property_toggle import Toggle
from ..config import theme as theme_config
from ..core.property_numeric import Numeric
from ..lib.assets import add_nodes_modifier
from ..lib.mesh_analysis import MeshAnalysis
from ..lib.indicators import indicator_radius
from ..core.property_options_list import OptionsList
from ..core.property_helpers import step_hook_prefer_even
from ..core.base_modal_operator_modifier import ModifierKind
from ..lib.gizmos import axis_color, draw_axis_span, emphasis_alpha
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_path_extrude(ModifierModalOperator):
    bl_idname = "object.relay_path_extrude"
    bl_label = "Path Extrude"
    bl_description = describe("Add a path extrude modifier to the selected object")

    recall_modifier_type = "NODES"
    MODIFIER_KIND = ModifierKind.NODES
    NODE_GROUP = "Relay.PathExtrude"
    RECALL_NOUN = "path extrude"
    CREATE_NOUN = "a path extrude modifier"
    VIEWPORT_DRAWING = True
    MESH_ANALYSIS = [MeshAnalysis.WIREFRAMES, MeshAnalysis.FACE_ORIENTATION]
    MESH_AUDITS = [MeshAudit.OVERLAPPING_VERTICES, MeshAudit.UNAPPLIED_SCALE]

    AXIS_PROPERTIES = ("distance", "axis", "offset")

    overlay_properties = {
        "distance": Numeric(
            "Distance", 0.0,
            step=0.1, fine_step=0.05, min=0.0, unit="LENGTH",
        ),
        "offset": Numeric("Offset", 1.0, step=1.0, fine_step=0.1, min=-1.0, max=1.0),
        "steps": Numeric(
            "Steps", 1,
            step=2, fine_step=1, min=1, mouse_stepped=True, integer=True,
            step_hook=step_hook_prefer_even,
        ),
        "axis": OptionsList("Axis", {"X": 0, "Y": 1, "Z": 2}, default=2),
        "flip_normals": Toggle(
            "Flip Normals", False,
            description="Flip the normals of the generated geometry",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "distance"

    MODIFIER_FIELDS = {
        "axis": "Axis",
        "distance": "Distance",
        "offset": "Offset",
        "steps": "Steps",
        "flip_normals": "Flip Normals",
    }

    def _create_modifier(self, obj: Object) -> NodesModifier:
        return add_nodes_modifier(obj, self.NODE_GROUP)

    # The offset moves the extrusion between the two directions along the axis: at -1 it runs fully backward, and
    # at 1 fully forward. The indicator splits one span the same way, so an offset of zero divides it in half.
    def _draw_viewport_content(self) -> None:
        axis = self._get_property_value("axis")
        offset = self._get_property_value("offset")
        radius = indicator_radius(self.navigation_region_3d)
        color = axis_color(axis, emphasis_alpha(self.active_property_key in self.AXIS_PROPERTIES))
        forward = radius * (offset + 1.0) / 2.0
        backward = forward - radius

        for obj in self._modified_objects():
            matrix = obj.matrix_world

            draw_axis_span(matrix, axis, (backward, forward), color, self.draw_scale, self.navigation_region)
            draw_points([(matrix.translation)[:]], color, theme_config.DOT_SIZE_MEDIUM * self.draw_scale)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_path_extrude)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_path_extrude)
