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
from bpy.types import NodesModifier, Object

from ..lib.audits import MeshAudit
from ...common.shortcuts import describe
from ...common.drawing import draw_points
from ..core.property_toggle import Toggle
from ..config import theme as theme_config
from ..core.property_numeric import Numeric
from ..preferences.theme import theme_color
from ..lib.assets import add_nodes_modifier
from ..lib.mesh_analysis import MeshAnalysis
from ..lib.indicators import indicator_radius
from ..core.property_options_list import OptionsList
from ..core.property_helpers import step_hook_prefer_even
from ..core.base_modal_operator_modifier import ModifierKind
from ..lib.gizmos import axis_color, draw_axis_span, emphasis_alpha
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_revolve(ModifierModalOperator):
    bl_idname = "object.relay_revolve"
    bl_label = "Revolve"
    bl_description = describe("Add a revolve modifier to the selected object")

    recall_modifier_type = "NODES"
    MODIFIER_KIND = ModifierKind.NODES
    NODE_GROUP = "Relay.Revolve"
    RECALL_NOUN = "revolve"
    CREATE_NOUN = "a revolve modifier"
    VIEWPORT_DRAWING = True
    MESH_ANALYSIS = [MeshAnalysis.WIREFRAMES, MeshAnalysis.FACE_ORIENTATION]
    MESH_AUDITS = [MeshAudit.OVERLAPPING_VERTICES, MeshAudit.UNAPPLIED_SCALE]

    REVOLVE_AXIS_PROPERTIES = ("revolve_angle", "revolve_axis")
    OFFSET_AXIS_PROPERTIES = ("offset_amount", "offset_axis")

    overlay_properties = {
        "segments": Numeric(
            "Segments", 10,
            step=2, fine_step=1, min=3, mouse_stepped=True, integer=True,
            step_hook=step_hook_prefer_even,
        ),
        "revolve_angle": Numeric(
            "Revolve Angle", radians(180.0),
            step=radians(15.0), fine_step=radians(1.0), min=radians(-360.0), max=radians(360.0), unit="ANGLE",
        ),
        "offset_amount": Numeric(
            "Offset Amount", 1.0,
            step=0.1, fine_step=0.05, min=0.0, unit="LENGTH",
        ),
        "start_angle": Numeric(
            "Start Angle", radians(0.0),
            step=radians(15.0), fine_step=radians(1.0), min=radians(-180.0), max=radians(180.0),
            wrap=True, unit="ANGLE",
        ),
        "revolve_axis": OptionsList("Revolve Axis", {"X": 0, "Y": 1, "Z": 2}, default=2, shortcut="A"),
        "offset_axis": OptionsList("Offset Axis", {"X": 0, "Y": 1, "Z": 2}, default=1),
        "generate_caps": Toggle("Generate Caps", True, description="Fill the open ends of the revolution"),
        "cap": OptionsList(
            "Cap", {"Start": 0, "End": 1, "Both": 2}, default=2,
            description="The ends the caps are filled at",
            visible_when=lambda values: values["generate_caps"],
            retain_when_hidden=True,
        ),
        "flip_extrusion_normals": Toggle(
            "Flip Extrusion Normals", False,
            description="Flip the normals of the generated geometry",
        ),
        "flip_cap_normals": Toggle(
            "Flip Cap Normals", False,
            description="Flip the normals of the caps",
            visible_when=lambda values: values["generate_caps"],
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "revolve_angle"

    MODIFIER_FIELDS = {
        "segments": "Segments",
        "revolve_axis": "Revolve Axis",
        "revolve_angle": "Revolve Angle",
        "start_angle": "Start Angle",
        "offset_axis": "Offset Axis",
        "offset_amount": "Offset Amount",
        "flip_extrusion_normals": "Flip Extrusion Normals",
        "generate_caps": "Generate Caps",
        "cap": "Cap",
        "flip_cap_normals": "Flip Cap Normals",
    }

    def _create_modifier(self, obj: Object) -> NodesModifier:
        return add_nodes_modifier(obj, self.NODE_GROUP)

    # If both lines used their axis colours, they could not be told apart, so only the
    # revolve axis uses its axis colour and the offset axis is drawn in a fixed colour.
    def _draw_viewport_content(self) -> None:
        active = self.active_property_key
        revolve_axis = self._get_property_value("revolve_axis")
        offset_axis = self._get_property_value("offset_axis")
        radius = indicator_radius(self.navigation_region_3d)
        revolve_color = axis_color(revolve_axis, emphasis_alpha(active in self.REVOLVE_AXIS_PROPERTIES))
        offset_color = (*theme_color(theme_config.STATIC), emphasis_alpha(active in self.OFFSET_AXIS_PROPERTIES))
        extents = (-radius, radius)

        for obj in self._modified_objects():
            matrix = obj.matrix_world

            draw_axis_span(matrix, offset_axis, extents, offset_color, self.draw_scale, self.navigation_region)
            draw_axis_span(matrix, revolve_axis, extents, revolve_color, self.draw_scale, self.navigation_region)
            draw_points([(matrix.translation)[:]], revolve_color, theme_config.DOT_SIZE_MEDIUM * self.draw_scale)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_revolve)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_revolve)
