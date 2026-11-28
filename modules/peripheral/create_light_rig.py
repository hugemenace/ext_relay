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


import random

from typing import cast
from math import tau, radians
from mathutils import Color, Vector
from collections.abc import Sequence
from bpy.types import Context, Object

from ...common.shortcuts import describe
from ..core.property_action import Action
from ..core.property_toggle import Toggle
from ..config.light_rig import LightLayout
from ..core.property_numeric import Numeric
from ...common.operators import OperatorResult
from ..core.property_helpers import format_numeric
from ..config import light_rig as light_rig_config
from ..core.property_options_list import OptionsList
from ...common.viewports import hide_viewport_overlays, set_overlay_state
from ...common.polling import SELECTED_OBJECTS, ctx_selected_objects, poll_with_message
from ..lib.indicators import draw_direction_rays, draw_indicator_point, indicator_radius
from ..lib.color_harmony import LightPalette, harmony_palette, hue_from_turn, key_preview_palette
from ..core.base_modal_operator import BaseModalOperator, register_modal_operator, unregister_modal_operator
from ...common.objects import (
    create_empty_object, objects_bounds_center, objects_bounds_radius, remove_object, select_only,
)
from ..lib.lights import (
    LightPlacement, LightPose, add_damped_track, apply_light, create_area_light, key_only_placements, light_direction,
    parent_at_origin, rig_placements, roll_poses,
)


BROAD = "BROAD"
FINE = "FINE"


class OBJECT_OT_relay_create_light_rig(BaseModalOperator):
    bl_idname = "object.relay_create_light_rig"
    bl_label = "Lighting Rig"
    bl_description = describe("Build a three-point light rig around the selected objects")

    VIEWPORT_DRAWING = True

    STAGES = {BROAD: "Broad", FINE: "Fine"}

    overlay_properties = {
        "randomize": Action(
            "Randomize Rig", shortcut="R", stage=BROAD,
            description="Randomize the light positions, rig rotation, harmony, and hue",
        ),
        "rotation": Numeric(
            "Rotation", 0.0,
            step=radians(15.0), fine_step=radians(5.0), min=0.0, max=tau, wrap=True, unit="ANGLE",
            description="Rotation of the rig around the target",
            stage=BROAD, retain_when_hidden=True,
        ),
        "elevation": Numeric(
            "Elevation", light_rig_config.DEFAULT_ELEVATION,
            step=radians(5.0), fine_step=radians(1.0),
            min=light_rig_config.MINIMUM_ELEVATION, max=light_rig_config.MAXIMUM_ELEVATION, unit="ANGLE",
            description="Raise or lower the key & fill lights",
            stage=BROAD, retain_when_hidden=True,
        ),
        "rim_height": Numeric(
            "Rim Height", light_rig_config.DEFAULT_RIM_HEIGHT,
            step=radians(5.0), fine_step=radians(1.0),
            min=light_rig_config.MINIMUM_RIM_HEIGHT, max=light_rig_config.MAXIMUM_RIM_HEIGHT, unit="ANGLE",
            description="Raise or lower the rim light",
            stage=BROAD, retain_when_hidden=True,
        ),
        "freeze_rotation": Toggle(
            "Freeze Rotation", False,
            description="Hold the rig rotation through a randomize",
            stage=BROAD, retain_when_hidden=True,
        ),
        "key_preview": Toggle(
            "Key Preview", False,
            description="Preview only the key light in red",
            stage=BROAD,
        ),
        "hue": Numeric(
            "Hue", light_rig_config.DEFAULT_HUE,
            step=radians(15.0), fine_step=radians(5.0), min=0.0, max=tau, wrap=True, unit="ANGLE",
            description="Colour of the key light",
            stage=FINE, retain_when_hidden=True,
        ),
        "distance": Numeric(
            "Distance", 1.0,
            step=0.1, fine_step=0.05, min=0.0, unit="LENGTH",
            description="Distance of the lights from the target",
            stage=FINE, retain_when_hidden=True,
        ),
        "softness": Numeric(
            "Softness", 1.0,
            step=0.1, fine_step=0.01, min=0.01, unit="LENGTH",
            description="Area size of the lights",
            stage=FINE, retain_when_hidden=True,
        ),
        "power": Numeric(
            "Power", 1.0,
            min=0.0, mouse_sensitivity_scalar=50.0, ui_formatter=format_numeric(" W", 0),
            description="Brightness of the key light",
            stage=FINE, retain_when_hidden=True,
        ),
        "contrast": Numeric(
            "Fill Factor", light_rig_config.DEFAULT_CONTRAST,
            step=0.05, fine_step=0.01,
            min=light_rig_config.MINIMUM_CONTRAST, max=light_rig_config.MAXIMUM_CONTRAST,
            description="Fill brightness as a fraction of the key",
            stage=FINE, retain_when_hidden=True,
        ),
        "harmony": OptionsList(
            "Harmony", light_rig_config.HARMONIES,
            stage=FINE, retain_when_hidden=True,
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = ("rotation", "distance")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_OBJECTS)

    def _on_invoke(self, context: Context) -> None:
        # Blender's overlays cover the object being lit, so they are hidden while the
        # operator runs and restored afterwards. Relay draws the rig's indicators itself.
        self.viewport_overlays = hide_viewport_overlays(self.draw_area)
        self.targets = list(ctx_selected_objects(context))
        self.previous_selection = list(self.targets)
        self.center = objects_bounds_center(self.targets)
        self.radius = max(objects_bounds_radius(self.targets, self.center), light_rig_config.MINIMUM_RADIUS)

        self.poses = roll_poses(light_rig_config.LAYOUTS)

        self._seed_scaled_properties()
        self._build_rig(context)

    # Distance, softness and power depend on the size of the target, so their defaults are set once
    # the target's radius is known. The minimum distance keeps every light outside the target.
    def _seed_scaled_properties(self) -> None:
        distance = self.radius * light_rig_config.DISTANCE_SCALE
        power = distance * distance * light_rig_config.POWER_SCALE

        distance_property = cast(Numeric, self.properties_state["distance"])
        power_property = cast(Numeric, self.properties_state["power"])

        distance_property.min = self.radius * light_rig_config.DISTANCE_FLOOR_SCALE
        self._set_property_default("distance", distance)
        self._set_property_default("softness", self.radius * light_rig_config.SOFTNESS_SCALE)

        power_property.step = power * light_rig_config.POWER_STEP_FRACTION
        power_property.fine_step = power * light_rig_config.POWER_FINE_STEP_FRACTION
        self._set_property_default("power", power)

    def _build_rig(self, context: Context) -> None:
        collection = context.collection
        assert collection is not None

        self.empty = create_empty_object(
            light_rig_config.RIG_NAME, light_rig_config.EMPTY_DISPLAY_TYPE,
            self.radius * light_rig_config.EMPTY_RADIUS_SCALE, collection)

        self.empty.location = self.center
        self.lights = [
            create_area_light(layout.name, self.radius, collection)
            for layout in light_rig_config.LAYOUTS]

        for light in self.lights:
            parent_at_origin(light, self.empty)
            add_damped_track(light, self.empty, light_rig_config.TRACK_AXIS)

        self.created: list[Object] = [self.empty, *self.lights]

    # A roll changes how the rig looks, not its size, so distance, softness and power are left
    # unchanged. The height settings are reset to zero along with the new poses they offset.
    def _on_action(self, context: Context, key: str) -> None:
        harmony_property = cast(OptionsList, self.properties_state["harmony"])
        frozen = self._get_property_value("freeze_rotation")

        self.poses = roll_poses(light_rig_config.LAYOUTS, self._held_poses(frozen))

        # Freezing the rotation keeps the rig facing the same way across rolls, so several
        # rigs can be compared. It also holds the key's pose, so the elevation that the
        # key shares with the fill is not reset either, to keep the key from moving.
        if not frozen:
            self._set_property_value("rotation", random.uniform(0.0, tau))
            self._set_property_value("elevation", light_rig_config.DEFAULT_ELEVATION)

        self._set_property_value("harmony", random.randrange(len(harmony_property.labels)))
        self._set_property_value("hue", random.uniform(0.0, tau))
        self._set_property_value("rim_height", light_rig_config.DEFAULT_RIM_HEIGHT)

    def _held_poses(self, frozen: bool) -> dict[LightLayout, LightPose]:
        if not frozen:
            return {}

        index = light_rig_config.LAYOUTS.index(light_rig_config.KEY_LAYOUT)

        return {light_rig_config.KEY_LAYOUT: self.poses[index]}

    def _finish(self, context: Context) -> OperatorResult:
        if self._at_stage(BROAD):
            return self._enter_fine_stage(context)

        return super()._finish(context)

    # The preview mutes two of the three lights, so the fine settings would have no
    # visible effect under it. The preview is turned off here, and unlike the other
    # broad settings it is not retained, so going back to the broad stage leaves it off.
    def _enter_fine_stage(self, context: Context) -> OperatorResult:
        self._set_stage(FINE)
        self._set_property_value("key_preview", False)

        return self._changed(context)

    def _on_undo(self, context: Context) -> None:
        if self._at_stage(FINE):
            self._set_stage(BROAD)

    # The preview is applied on top of the full rig, so every setting still updates the muted lights.
    # Turning the preview off shows a rig that already has every change made during the preview.
    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        rotation = self._get_property_value("rotation")
        self.empty.rotation_euler.z = rotation

        palette = harmony_palette(
            self._get_property_value("harmony"), hue_from_turn(self._get_property_value("hue")))
        placements = rig_placements(
            light_rig_config.LAYOUTS,
            self.poses,
            self._get_property_value("distance"),
            self._get_property_value("elevation"),
            self._get_property_value("rim_height"),
            self._get_property_value("softness"),
            self._get_property_value("power"),
            self._get_property_value("contrast"))

        if self._get_property_value("key_preview"):
            palette = key_preview_palette()
            placements = key_only_placements(light_rig_config.LAYOUTS, placements)

        for light, color, placement in zip(self.lights, palette, placements, strict=False):
            apply_light(light, color, placement)

        self.rays = self._direction_rays(rotation, palette, placements)

    # During the preview, a ray to a muted light would still look like part
    # of the rig, so only the key light's ray is drawn, in the preview's red.
    def _direction_rays(
        self, rotation: float, palette: LightPalette, placements: Sequence[LightPlacement],
    ) -> list[tuple[Vector, Color]]:
        previewing = self._get_property_value("key_preview")

        return [
            (light_direction(placement.offset, rotation), color)
            for layout, color, placement in zip(light_rig_config.LAYOUTS, palette, placements, strict=False)
            if not previewing or layout is light_rig_config.KEY_LAYOUT
        ]

    def _draw_viewport_content(self) -> None:
        radius = indicator_radius(self.navigation_region_3d, self.radius)
        length = radius * light_rig_config.RAY_LENGTH_SCALE

        draw_direction_rays(self.center, self.rays, length, self.draw_scale, self.navigation_region)
        draw_indicator_point(self.center, self.draw_scale)

    def _on_cancel(self, context: Context) -> None:
        for obj in self.created:
            remove_object(obj)

        select_only(context, self.previous_selection)

    def _on_finish(self, context: Context) -> None:
        select_only(context, [self.empty])
        self.report({"INFO"}, f"Created {light_rig_config.RIG_NAME} around {len(self.targets)} objects")

    def _teardown(self, context: Context) -> None:
        set_overlay_state(self.draw_area, self.viewport_overlays)

        super()._teardown(context)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_create_light_rig)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_create_light_rig)
