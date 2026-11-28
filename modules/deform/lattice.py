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

from typing import Any, cast
from bpy.types import Context, Lattice, LatticeModifier, Modifier, Object

from ...common.shortcuts import describe
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..config import lattice as lattice_config
from ...common.modifiers import add_lattice_modifier
from ..core.property_options_list import OptionsList
from ..lib.util_objects import set_util, util_is_orphaned
from ...common.objects import parent_keeping_transform, remove_object
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator
from ...common.lattices import (
    AXIS_COUNT, common_flat_axes, create_lattice_object, lattice_interpolation, lattice_matrix, lattice_resolution,
    lattice_snapshot, modifier_lattice, restore_lattice, set_lattice_interpolation, set_lattice_resolution,
)


UNIFORM = "UNIFORM"
PER_AXIS = "PER_AXIS"

RESOLUTION_KEYS = ("points_u", "points_v", "points_w")


class OBJECT_OT_relay_lattice(ModifierModalOperator):
    bl_idname = "object.relay_lattice"
    bl_label = "Lattice"
    bl_description = describe("Wrap the selected object in a lattice and deform it")

    recall_modifier_type = "LATTICE"
    RECALL_NOUN = "lattice"
    CREATE_NOUN = "a lattice"

    overlay_properties = {
        "resolution_mode": OptionsList(
            "Resolution", {"Uniform": UNIFORM, "Per Axis": PER_AXIS},
            description="Adjust directions uniformly or individually",
        ),
        "points": Numeric(
            "Points", lattice_config.DEFAULT_RESOLUTION,
            step=1, fine_step=1,
            min=lattice_config.MINIMUM_RESOLUTION, max=lattice_config.MAXIMUM_RESOLUTION,
            mouse_stepped=True, integer=True,
            visible_when=lambda values: values["resolution_mode"] == UNIFORM,
        ),
        "points_u": Numeric(
            "Points U", lattice_config.DEFAULT_RESOLUTION,
            step=1, fine_step=1,
            min=lattice_config.MINIMUM_RESOLUTION, max=lattice_config.MAXIMUM_RESOLUTION,
            mouse_stepped=True, integer=True,
            visible_when=lambda values: values["resolution_mode"] == PER_AXIS,
        ),
        "points_v": Numeric(
            "Points V", lattice_config.DEFAULT_RESOLUTION,
            step=1, fine_step=1,
            min=lattice_config.MINIMUM_RESOLUTION, max=lattice_config.MAXIMUM_RESOLUTION,
            mouse_stepped=True, integer=True,
            visible_when=lambda values: values["resolution_mode"] == PER_AXIS,
        ),
        "points_w": Numeric(
            "Points W", lattice_config.DEFAULT_RESOLUTION,
            step=1, fine_step=1,
            min=lattice_config.MINIMUM_RESOLUTION, max=lattice_config.MAXIMUM_RESOLUTION,
            mouse_stepped=True, integer=True,
            visible_when=lambda values: values["resolution_mode"] == PER_AXIS,
        ),
        "interpolation": OptionsList(
            "Interpolation",
            {
                "Linear": "KEY_LINEAR",
                "Cardinal": "KEY_CARDINAL",
                "Catmull-Rom": "KEY_CATMULL_ROM",
                "BSpline": "KEY_BSPLINE",
            },
            default=3,
        ),
        "outside": Toggle(
            "Outside", False,
            description="Only display and take into account the outer points",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = ["points", "points_u"]

    @classmethod
    def can_be_recalled(cls, modifier: Modifier, properties: dict[str, Any]) -> bool:
        return modifier_lattice(modifier) is not None

    def _on_invoke(self, context: Context) -> None:
        self.created_lattices: list[Object] = []
        self.flat_axes = self._resolve_flat_axes(context)
        self._pin_flat_resolution()

        super()._on_invoke(context)

    # A recall keeps the lattice as it is and does not limit any point
    # count, so only a new lattice checks its targets for a flat axis.
    def _resolve_flat_axes(self, context: Context) -> tuple[bool, ...]:
        if self.recall_mode:
            return (False,) * AXIS_COUNT

        return common_flat_axes(self._modifier_targets(context))

    # A flat axis only needs one layer of points. Both the maximum and the
    # default are set to that count, so a reset cannot give the axis more points.
    def _pin_flat_resolution(self) -> None:
        for key, flat in zip(RESOLUTION_KEYS, self.flat_axes, strict=True):
            if flat:
                cast(Numeric, self.properties_state[key]).max = lattice_config.FLAT_RESOLUTION
                self._set_property_default(key, lattice_config.FLAT_RESOLUTION)

    def _axis_resolution(self) -> tuple[int, ...]:
        if self._get_property_value("resolution_mode") == UNIFORM:
            points = [int(self._get_property_value("points"))] * AXIS_COUNT
        else:
            points = [int(self._get_property_value(key)) for key in RESOLUTION_KEYS]

        return tuple(
            lattice_config.FLAT_RESOLUTION if flat else count
            for count, flat in zip(points, self.flat_axes, strict=True))

    # Each object gets its own lattice, sized to fit it and parented to it so that the two move
    # together. The lattice is marked as a util so that the visibility and cleanup tools include it.
    def _create_modifier(self, obj: Object) -> LatticeModifier:
        lattice = create_lattice_object(
            lattice_config.OBJECT_NAME, lattice_matrix(obj), obj.users_collection)

        parent_keeping_transform(lattice, obj)
        set_util(lattice)
        self.created_lattices.append(lattice)

        return add_lattice_modifier(obj, lattice)

    def _lattice_of(self, modifier: Modifier) -> Lattice:
        lattice = modifier_lattice(modifier)
        assert lattice is not None

        return lattice

    # Every setting this operator changes is on the lattice, not the modifier, so
    # `MODIFIER_FIELDS` is empty and these methods read and write the lattice data directly.
    def _write_modifier(self, modifier: Modifier) -> None:
        lattice = self._lattice_of(modifier)

        set_lattice_resolution(lattice, self._axis_resolution())
        set_lattice_interpolation(lattice, (self._get_property_value("interpolation"),) * AXIS_COUNT)
        lattice.use_outside = self._get_property_value("outside")

    def _read_modifier(self, modifier: Modifier) -> None:
        lattice = self._lattice_of(modifier)
        resolution = lattice_resolution(lattice)

        self.set_resolved_value("resolution_mode", UNIFORM if len(set(resolution)) == 1 else PER_AXIS)
        self.set_resolved_value("points", resolution[0])

        for key, points in zip(RESOLUTION_KEYS, resolution, strict=True):
            self.set_resolved_value(key, points)

        self.set_resolved_value("interpolation", lattice_interpolation(lattice)[0])
        self.set_resolved_value("outside", lattice.use_outside)

    def _snapshot_modifier(self, modifier: Modifier) -> dict[str, Any]:
        return lattice_snapshot(self._lattice_of(modifier))

    def _restore_modifier(self, modifier: Modifier, snapshot: dict[str, Any]) -> None:
        restore_lattice(self._lattice_of(modifier), snapshot)

    def _on_cancel(self, context: Context) -> None:
        super()._on_cancel(context)

        for lattice in self.created_lattices:
            remove_object(lattice)

    # Removing the modifier leaves its lattice behind, and a lattice that nothing else uses is removed as well. The
    # lattice is read from the modifier first, because the modifier no longer exists after the base class removes it.
    def _on_delete(self, modifier: Modifier) -> None:
        lattice = cast(LatticeModifier, modifier).object

        super()._on_delete(modifier)

        if lattice is not None and util_is_orphaned(bpy.context, lattice):
            remove_object(lattice)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_lattice)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_lattice)
