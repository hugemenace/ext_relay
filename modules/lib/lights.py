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
import random

from typing import NamedTuple, cast
from mathutils import Color, Matrix, Vector
from collections.abc import Mapping, Sequence
from bpy.types import AreaLight, Collection, DampedTrackConstraint, Object

from ..config.light_rig import LightLayout
from ..config import light_rig as light_rig_config


class LightPose(NamedTuple):
    azimuth: float
    elevation: float
    distance_jitter: float
    power_jitter: float


class LightPlacement(NamedTuple):
    offset: Vector
    energy: float
    size: float


def create_area_light(name: str, size: float, collection: Collection) -> Object:
    light = cast(AreaLight, bpy.data.lights.new(name, "AREA"))
    light.size = size

    obj = bpy.data.objects.new(name, light)
    collection.objects.link(obj)

    return obj


def add_damped_track(obj: Object, target: Object, track_axis: str) -> DampedTrackConstraint:
    constraint = cast(DampedTrackConstraint, obj.constraints.new("DAMPED_TRACK"))
    constraint.target = target
    # The stubs type the track axis as a literal enum, and the caller passes one of its values.
    constraint.track_axis = track_axis  # pyright: ignore[reportAttributeAccessIssue]

    return constraint


# With an identity parent inverse, the child's basis is its offset in the parent's space,
# so rotating the parent moves the child around it. Keeping the child's transform would
# include the rig's rotation in the offset, and the next write would apply it twice.
def parent_at_origin(child: Object, parent: Object) -> None:
    child.parent = parent
    child.matrix_parent_inverse = Matrix.Identity(4)


# The offset starts in front of the target on -Y, is raised by the elevation, then turned around
# Z by the azimuth. A row vector multiplied by a matrix is rotated by the matrix's transpose,
# which reverses each angle. That reversal already makes a positive elevation raise the offset,
# so only the azimuth is negated, to make a positive azimuth turn counter-clockwise.
def orbit_offset(azimuth: float, elevation: float, distance: float) -> Vector:
    return Vector((0.0, -distance, 0.0)) @ Matrix.Rotation(elevation, 3, "X") @ Matrix.Rotation(-azimuth, 3, "Z")


# A light's offset is in the space of the empty that the rotation setting turns, so it is not a world direction.
# Rotating the offset by the same angle gives the world direction without waiting for a depsgraph update.
def light_direction(offset: Vector, rotation: float) -> Vector:
    return (Matrix.Rotation(rotation, 3, "Z") @ offset).normalized()


def place_light(light: Object, offset: Vector) -> None:
    light.matrix_basis = Matrix.Translation((offset)[:])


def apply_light(light: Object, color: Color, placement: LightPlacement) -> None:
    data = cast(AreaLight, light.data)
    data.color = color
    data.energy = placement.energy
    data.size = placement.size

    place_light(light, placement.offset)


def layout_power_factor(layout: LightLayout, contrast: float) -> float:
    if layout is light_rig_config.FILL_LAYOUT:
        return contrast

    return layout.power_factor


# The fill's angle from the key and its side are rolled separately, so the fill is
# never placed on top of the key. A single range across both sides would include zero.
def roll_fill_azimuth(generator: random.Random) -> float:
    magnitude = generator.uniform(
        light_rig_config.MINIMUM_FILL_AZIMUTH, light_rig_config.MAXIMUM_FILL_AZIMUTH)

    return magnitude * generator.choice((-1.0, 1.0))


# The other lights are placed relative to the key, so the key's azimuth is never rolled.
# The fill is rolled to one side of the key, and the rim around the opposite side.
def roll_azimuth(layout: LightLayout, generator: random.Random) -> float:
    if layout is light_rig_config.KEY_LAYOUT:
        return light_rig_config.KEY_AZIMUTH

    if layout is light_rig_config.FILL_LAYOUT:
        return roll_fill_azimuth(generator)

    spread = light_rig_config.RIM_AZIMUTH_SPREAD

    return light_rig_config.RIM_AZIMUTH + generator.uniform(-spread, spread)


def roll_elevation(layout: LightLayout, generator: random.Random) -> float:
    if layout is light_rig_config.KEY_LAYOUT:
        return generator.uniform(
            light_rig_config.MINIMUM_KEY_ELEVATION, light_rig_config.MAXIMUM_KEY_ELEVATION)

    if layout is light_rig_config.FILL_LAYOUT:
        return generator.uniform(
            light_rig_config.MINIMUM_FILL_ELEVATION, light_rig_config.MAXIMUM_FILL_ELEVATION)

    return generator.uniform(
        light_rig_config.MINIMUM_RIM_ELEVATION, light_rig_config.MAXIMUM_RIM_ELEVATION)


# A held pose keeps its position through the roll, so a frozen light does not move.
# Only its power is rolled again, because freezing a light only holds its position.
def roll_pose(layout: LightLayout, held: LightPose | None, generator: random.Random) -> LightPose:
    power_jitter = light_rig_config.POWER_JITTER
    power = generator.uniform(-power_jitter, power_jitter)

    if held is not None:
        return held._replace(power_jitter=power)

    jitter = light_rig_config.DISTANCE_JITTER

    return LightPose(
        roll_azimuth(layout, generator),
        roll_elevation(layout, generator),
        generator.uniform(-jitter, jitter),
        power)


# Poses are rolled once and then kept, so the settings are offsets from a fixed arrangement instead
# of inputs to the roll. This keeps the lights from jumping around every time a setting changes.
def roll_poses(
    layouts: Sequence[LightLayout], held: Mapping[LightLayout, LightPose] | None = None,
) -> list[LightPose]:
    generator = random.Random()
    poses = held or {}

    return [roll_pose(layout, poses.get(layout), generator) for layout in layouts]


# Both settings are added to a light's rolled elevation instead of replacing it, so setting them back to zero returns
# the rig to its rolled heights. The rim light has its own setting, and the key and fill share the other one.
def pose_elevation(layout: LightLayout, pose: LightPose, elevation: float, rim_height: float) -> float:
    if layout is light_rig_config.RIM_LAYOUT:
        return pose.elevation + rim_height

    return pose.elevation + elevation


def rig_placements(
    layouts: Sequence[LightLayout], poses: Sequence[LightPose], distance: float,
    elevation: float, rim_height: float, softness: float, power: float, contrast: float,
) -> list[LightPlacement]:
    placements = []

    for layout, pose in zip(layouts, poses, strict=False):
        offset = orbit_offset(
            pose.azimuth,
            pose_elevation(layout, pose, elevation, rim_height),
            distance * layout.distance_factor * (1.0 + pose.distance_jitter))

        energy = power * layout_power_factor(layout, contrast) * (1.0 + pose.power_jitter)
        placements.append(LightPlacement(offset, max(energy, 0.0), softness * layout.size_factor))

    return placements


# Only the power of the other lights is set to zero, so every other setting still applies
# to the muted lights, and the rig is complete again as soon as the preview ends.
def key_only_placements(
    layouts: Sequence[LightLayout], placements: Sequence[LightPlacement],
) -> list[LightPlacement]:
    return [
        placement if layout is light_rig_config.KEY_LAYOUT else placement._replace(energy=0.0)
        for layout, placement in zip(layouts, placements, strict=False)
    ]
