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


import time
import enum

from typing import NamedTuple
from bpy.types import Depsgraph, Object
from collections.abc import Callable, Sequence

from ..config import audit as audit_config
from ...common.meshes import evaluated_mesh, has_overlapping_vertices
from ...common.objects import has_unapplied_rotation, has_unapplied_scale


class MeshAudit(enum.Enum):
    OVERLAPPING_VERTICES = enum.auto()
    UNAPPLIED_SCALE = enum.auto()
    UNAPPLIED_ROTATION = enum.auto()


TRANSFORM_CHECKS: dict[MeshAudit, tuple[str, Callable[[Object], bool]]] = {
    MeshAudit.UNAPPLIED_SCALE: (
        audit_config.LABEL_UNAPPLIED_SCALE, has_unapplied_scale),
    MeshAudit.UNAPPLIED_ROTATION: (
        audit_config.LABEL_UNAPPLIED_ROTATION, has_unapplied_rotation),
}


class Audit(NamedTuple):
    issues: list[str]
    live: bool


class Overlap(NamedTuple):
    overlapping: bool
    within_budget: bool


def overlapping_within_budget(depsgraph: Depsgraph, objects: Sequence[Object]) -> Overlap:
    started = time.perf_counter()
    overlapping = False

    for obj in objects:
        # Modifiers create most overlapping vertices, so the check reads the evaluated mesh.
        mesh = evaluated_mesh(depsgraph, obj)

        if mesh is None:
            continue

        if len(mesh.vertices) > audit_config.OVERLAP_VERTEX_LIMIT:
            return Overlap(overlapping, False)

        overlapping = overlapping or has_overlapping_vertices(mesh)

    return Overlap(overlapping, time.perf_counter() - started <= audit_config.OVERLAP_TIME_LIMIT)


def audit_objects(
    depsgraph: Depsgraph, objects: Sequence[Object], audits: Sequence[MeshAudit]
) -> Audit:
    issues: list[str] = []
    live = True

    if MeshAudit.OVERLAPPING_VERTICES in audits:
        overlap = overlapping_within_budget(depsgraph, objects)
        live = overlap.within_budget

        if overlap.overlapping:
            issues.append(audit_config.LABEL_OVERLAPPING_VERTICES)

    issues.extend(
        label for audit, (label, check) in TRANSFORM_CHECKS.items()
        if audit in audits and any(check(obj) for obj in objects))

    if not live:
        issues.append(audit_config.LABEL_OVERLAP_CHECK_DISABLED)

    return Audit(issues, live)
