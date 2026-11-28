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


from bpy.types import Object, SolidifyModifier

from ..lib.audits import MeshAudit
from ...common.shortcuts import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..lib.mesh_analysis import MeshAnalysis
from ..core.property_options_list import OptionsList
from ...common.modifiers import add_solidify_modifier
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class OBJECT_OT_relay_solidify(ModifierModalOperator):
    bl_idname = "object.relay_solidify"
    bl_label = "Solidify"
    bl_description = describe("Add a solidify modifier to the selected object")

    recall_modifier_type = "SOLIDIFY"
    RECALL_NOUN = "solidify"
    CREATE_NOUN = "a solidify modifier"
    MESH_ANALYSIS = [MeshAnalysis.WIREFRAMES, MeshAnalysis.FACE_ORIENTATION]
    MESH_AUDITS = [MeshAudit.OVERLAPPING_VERTICES, MeshAudit.UNAPPLIED_SCALE]

    overlay_properties = {
        "thickness": Numeric(
            "Thickness", 0.1,
            step=0.1, fine_step=0.05, min=0.0, unit="LENGTH",
        ),
        "offset": Numeric("Offset", 0.0, step=1.0, fine_step=0.1, min=-1.0, max=1.0),
        "mode": OptionsList("Mode", {"Simple": "EXTRUDE", "Complex": "NON_MANIFOLD"}),
        "flip_normals": Toggle(
            "Flip Normals", False,
            description="Flip the normals of the generated geometry",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "thickness"

    MODIFIER_FIELDS = {
        "mode": "solidify_mode",
        "thickness": "thickness",
        "offset": "offset",
        "flip_normals": "use_flip_normals",
    }

    def _create_modifier(self, obj: Object) -> SolidifyModifier:
        return add_solidify_modifier(obj)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_solidify)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_solidify)
