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


from typing import Any, cast
from mathutils import Vector
from collections.abc import Sequence
from bpy.types import Context, MirrorModifier, Modifier, Object

from ...common.shortcuts import describe
from ..lib.gizmos import draw_axis_gizmo
from ..core.property_toggle import Toggle
from ..lib.indicators import indicator_radius
from ..config import drawing as drawing_config
from ...common.objects import objects_bounds_radius
from ...common.modifiers import add_mirror_modifier
from ..core.property_options_list import OptionsList
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator
from ...common.polling import ctx_active_object, ctx_has_at_least_selected, ctx_selected_objects


class OBJECT_OT_relay_mirror(ModifierModalOperator):
    bl_idname = "object.relay_mirror"
    bl_label = "Mirror"
    bl_description = describe("Add a mirror modifier to the selected object")

    recall_modifier_type = "MIRROR"
    RECALL_NOUN = "mirror"
    CREATE_NOUN = "a mirror modifier"
    VIEWPORT_DRAWING = True

    target_object = None

    overlay_properties = {
        "axis": OptionsList("Axis", {"X": 0, "Y": 1, "Z": 2}),
        "flipped": Toggle("Flipped", False, description="Keep the opposite side of the mirror plane"),
    }

    DEFAULT_ACTIVE_PROPERTY = "axis"

    # Every field this operator sets is an array with one element for each axis, and `MODIFIER_FIELDS` can only
    # assign a whole field. The fields are therefore written by hand, and listed here so that a cancel restores them.
    MODIFIER_FIELDS = {}
    EXTRA_SNAPSHOT_FIELDS = ("use_axis", "use_bisect_axis", "use_bisect_flip_axis")

    # The overlay only has one axis and a flip, so only a modifier in that form can be recalled. A
    # modifier that the user has changed by hand to other settings cannot be shown in the overlay.
    @classmethod
    def can_be_recalled(cls, modifier: Modifier, properties: dict[str, Any]) -> bool:
        assert isinstance(modifier, MirrorModifier)

        use_axis = tuple(modifier.use_axis)
        use_bisect_axis = tuple(modifier.use_bisect_axis)

        return use_axis.count(True) == 1 and use_axis == use_bisect_axis and modifier.use_clip

    def _create_modifier(self, obj: Object) -> MirrorModifier:
        return add_mirror_modifier(obj, self.target_object)

    def _modifier_targets(self, context: Context) -> Sequence[Object]:
        selected_objects = ctx_selected_objects(context)

        if self.target_object is None:
            return selected_objects

        return [obj for obj in selected_objects if obj is not self.target_object]

    def _on_invoke(self, context: Context) -> None:
        self.target_object = None

        if not self.recall_mode:
            self._resolve_target_object(context)

        super()._on_invoke(context)

        if self.recall_mode:
            modifier = cast(MirrorModifier, self.recall_modifier)

            self.target_object = modifier.mirror_object
            self._read_mirror_axes(modifier)

    # If more than one object is selected, the active object is the mirror target and
    # does not get a modifier itself. A single object is mirrored across its own axes.
    def _resolve_target_object(self, context: Context) -> None:
        if ctx_has_at_least_selected(context, 2):
            self.target_object = ctx_active_object(context)

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        super()._on_property_change(context, changed)

        for modifier in self._live_modifiers():
            self._write_mirror_axes(cast(MirrorModifier, modifier))

    def _write_mirror_axes(self, modifier: MirrorModifier) -> None:
        axis = self._get_property_value("axis")
        flipped = self._get_property_value("flipped")

        modifier.use_axis = tuple(index == axis for index in range(3))
        modifier.use_bisect_axis = tuple(index == axis for index in range(3))
        modifier.use_bisect_flip_axis = tuple(index == axis and flipped for index in range(3))

    # `can_be_recalled` only allows a modifier with a single axis
    # enabled, so that axis and its flip are all the overlay needs.
    def _read_mirror_axes(self, modifier: MirrorModifier) -> None:
        axis = next(index for index in range(3) if modifier.use_axis[index])

        self.set_resolved_value("axis", axis)
        self.set_resolved_value("flipped", modifier.use_bisect_flip_axis[axis])

    # A mirror object makes the modifier reflect across that object's axes, so the gizmo
    # is drawn on the target if there is one, and otherwise on the mirrored object.
    def _gizmo_object(self) -> Object:
        if self.target_object is not None:
            return self.target_object

        return self._modified_objects()[0]

    # A gizmo sized only by the objects would become tiny as the view zooms out, so `indicator_radius`
    # sets its minimum size. A large object still gets a gizmo that matches its size.
    def _gizmo_radius(self, origin: Vector) -> float:
        return max(
            objects_bounds_radius(self._modified_objects(), origin) * drawing_config.GIZMO_RADIUS_SCALE,
            indicator_radius(self.navigation_region_3d))

    def _draw_viewport_content(self) -> None:
        axis = self._get_property_value("axis")
        flipped = self._get_property_value("flipped")
        matrix = self._gizmo_object().matrix_world

        draw_axis_gizmo(
            matrix, self._gizmo_radius(matrix.translation), axis, flipped,
            self.draw_scale, self.navigation_region)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_mirror)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_mirror)
