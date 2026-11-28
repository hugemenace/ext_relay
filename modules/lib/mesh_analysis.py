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


import enum

from bpy.types import Area
from collections.abc import Sequence

from ..config import analysis as analysis_config
from ...common.viewports import overlay_state, set_overlay_state


class MeshAnalysis(enum.Enum):
    WIREFRAMES = enum.auto()
    FACE_ORIENTATION = enum.auto()


ANALYSIS_OVERLAYS: dict[MeshAnalysis, tuple[str, str]] = {
    MeshAnalysis.WIREFRAMES: (
        "show_wireframes", analysis_config.LABEL_WIREFRAMES),
    MeshAnalysis.FACE_ORIENTATION: (
        "show_face_orientation", analysis_config.LABEL_FACE_ORIENTATION),
}


def analysis_fields(analyses: Sequence[MeshAnalysis]) -> tuple[str, ...]:
    return tuple(
        field for analysis, (field, _) in ANALYSIS_OVERLAYS.items() if analysis in analyses)


def analysis_description(analyses: Sequence[MeshAnalysis]) -> str:
    labels = [
        label for analysis, (_, label) in ANALYSIS_OVERLAYS.items() if analysis in analyses]

    return analysis_config.DESCRIPTION_FORMAT.format(
        overlays=analysis_config.DESCRIPTION_SEPARATOR.join(labels))


def mesh_analysis_state(area: Area, analyses: Sequence[MeshAnalysis]) -> dict[str, bool]:
    return overlay_state(area, analysis_fields(analyses))


def set_mesh_analysis(area: Area, analyses: Sequence[MeshAnalysis], shown: bool) -> None:
    set_overlay_state(area, dict.fromkeys(analysis_fields(analyses), shown))
