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


import bpy

from typing import cast
from math import radians
from collections.abc import Sequence
from bpy.types import Context, Event, Modifier, NodesModifier, Object

from ..lib.audits import MeshAudit
from ...common.shortcuts import describe
from ..core.property_static import Static
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..lib.assets import add_nodes_modifier
from ..lib.mesh_analysis import MeshAnalysis
from ...common.operators import OperatorResult
from ..core.property_helpers import step_hook_prefer_even
from ..core.base_modal_operator_modifier import ModifierKind
from ...common.objects import parent_keeping_transform, remove_object
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ...common.node_groups import get_node_input, set_node_input, socket_identifier
from ..lib.util_objects import restore_util, set_util, snapshot_util, util_is_orphaned
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator
from ...common.polling import ctx_active_object, ctx_has_exactly_selected, ctx_other_selected_object


class OBJECT_OT_relay_sweep(ModifierModalOperator):
    bl_idname = "object.relay_sweep"
    bl_label = "Sweep"
    bl_description = describe("Sweep the first selected object along the active object")

    recall_modifier_type = "NODES"
    MODIFIER_KIND = ModifierKind.NODES
    NODE_GROUP = "Relay.Sweep"
    RECALL_NOUN = "sweep"
    CREATE_NOUN = "a sweep modifier"
    MESH_ANALYSIS = [MeshAnalysis.WIREFRAMES, MeshAnalysis.FACE_ORIENTATION]
    MESH_AUDITS = [MeshAudit.OVERLAPPING_VERTICES]

    profile_object = None
    profile_snapshot = None

    overlay_properties = {
        "profile": Static("Profile", "None", description="The object swept along the path"),
        "tilt": Numeric(
            "Tilt", radians(0.0),
            step=radians(15.0), fine_step=radians(1.0), min=radians(-180.0), max=radians(180.0),
            wrap=True, unit="ANGLE",
            description="Rotate the profile around the path",
        ),
        "twist": Numeric(
            "Twist", radians(0.0),
            step=radians(15.0), fine_step=radians(1.0), unit="ANGLE",
            description="Turn the profile progressively along the path",
        ),
        "fill_caps": Toggle("Fill Caps", True, description="Fill the open ends of the sweep"),
        "flip_normals": Toggle(
            "Flip Normals", False,
            description="Flip the normals of the generated geometry",
        ),
        "resample_path": Toggle(
            "Resample Path", False,
            description="Rebuild the path with evenly spaced points",
        ),
        "resample_count": Numeric(
            "Resample Count", 32,
            step=2, fine_step=1, min=2, mouse_stepped=True, integer=True,
            step_hook=step_hook_prefer_even,
            description="The number of points the path is rebuilt with",
            visible_when=lambda values: values["resample_path"],
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "tilt"

    MODIFIER_FIELDS = {
        "tilt": "Tilt",
        "twist": "Twist",
        "fill_caps": "Fill Caps",
        "flip_normals": "Flip Normals",
        "resample_path": "Resample Path",
        "resample_count": "Resample Count",
    }

    # A recall only has the modified object selected, so the two objects are only required
    # for a new sweep. The inherited poll already requires meshes and an active object.
    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if not self.recall_mode and not ctx_has_exactly_selected(context, 2):
            self.report({"WARNING"}, "Select two objects")

            return {"CANCELLED"}

        return super().invoke(context, event)

    def _modifier_targets(self, context: Context) -> Sequence[Object]:
        return [ctx_active_object(context)]

    def _on_invoke(self, context: Context) -> None:
        self.profile_object = None
        self.profile_snapshot = None

        if not self.recall_mode:
            self.profile_object = ctx_other_selected_object(context)
            self.profile_snapshot = snapshot_util(self.profile_object)

            self._set_property_value("profile", self.profile_object.name)

        super()._on_invoke(context)

    # The profile is parented to the target and made a util, so it moves with
    # the path, stays out of the render, and is found by the cleanup tools.
    def _create_modifier(self, obj: Object) -> NodesModifier:
        assert self.profile_object is not None
        modifier = add_nodes_modifier(obj, self.NODE_GROUP)

        set_node_input(modifier, socket_identifier(modifier, "Profile"), self.profile_object)
        parent_keeping_transform(self.profile_object, obj)
        set_util(self.profile_object)

        return modifier

    def _read_modifier(self, modifier: Modifier) -> None:
        profile = get_node_input(modifier, self._profile_socket(modifier))

        self._set_property_value("profile", profile.name if profile is not None else "None")

        super()._read_modifier(modifier)

    # The base class removes the modifier, but the profile still has the display
    # settings and parenting that this run gave it, so the profile is restored.
    def _on_cancel(self, context: Context) -> None:
        super()._on_cancel(context)

        if self.profile_snapshot is not None:
            restore_util(self.profile_snapshot)

    # Removing the modifier leaves the profile behind, and a profile that nothing else uses is removed as well. The
    # profile is read from the modifier first, because the modifier no longer exists after the base class removes it.
    def _on_delete(self, modifier: Modifier) -> None:
        profile = get_node_input(modifier, self._profile_socket(modifier))

        super()._on_delete(modifier)

        if profile is not None and util_is_orphaned(bpy.context, profile):
            remove_object(profile)

    # The profile comes from the selection and is not an overlay property,
    # so it is not in `MODIFIER_FIELDS` and its socket is looked up here.
    def _profile_socket(self, modifier: Modifier) -> str:
        return socket_identifier(cast(NodesModifier, modifier), "Profile")


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_sweep)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_sweep)
