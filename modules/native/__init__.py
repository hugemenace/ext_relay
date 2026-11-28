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


from typing import TYPE_CHECKING

from ...common.native import load_into


# `register()` adds the native module's exports to this module's globals.
# These declarations give them types and have no runtime definition.
if TYPE_CHECKING:
    def version() -> str: ...

    # Each name is imported as itself, so the type checker treats it as this module's own.
    from ...common.predict_analysers import ObjectAnalyser as ObjectAnalyser
    from ...common.predict_analysers import EditUvAnalyser as EditUvAnalyser
    from ...common.predict_analysers import EditMeshAnalyser as EditMeshAnalyser
    from ...common.predict_analysers import EditCurveAnalyser as EditCurveAnalyser
    from ...common.predict_analysers import EditLatticeAnalyser as EditLatticeAnalyser
    from ...common.predict_analysers import PoseArmatureAnalyser as PoseArmatureAnalyser
    from ...common.predict_analysers import EditArmatureAnalyser as EditArmatureAnalyser
    from ...common.predict_analysers import MeshShapeAnalyser as MeshShapeAnalyser
    from ...common.predict_analysers import MeshIntersectionAnalyser as MeshIntersectionAnalyser
    from ...common.predict_analysers import levenshtein_distance as levenshtein_distance
    from ...common.predict_analysers import strip_common_affixes as strip_common_affixes

ORDER = -90

NATIVE_AVAILABLE: bool = False


def register() -> None:
    global NATIVE_AVAILABLE

    # Other groups import `NATIVE_AVAILABLE` by name, so it keeps a constant's name although registration sets it.
    NATIVE_AVAILABLE = load_into(globals())  # pyright: ignore[reportConstantRedefinition]
