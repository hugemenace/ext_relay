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
    from ...common.predict_analyzers import ObjectAnalyzer as ObjectAnalyzer
    from ...common.predict_analyzers import EditUvAnalyzer as EditUvAnalyzer
    from ...common.predict_analyzers import EditMeshAnalyzer as EditMeshAnalyzer
    from ...common.predict_analyzers import EditCurveAnalyzer as EditCurveAnalyzer
    from ...common.predict_analyzers import EditLatticeAnalyzer as EditLatticeAnalyzer
    from ...common.predict_analyzers import PoseArmatureAnalyzer as PoseArmatureAnalyzer
    from ...common.predict_analyzers import EditArmatureAnalyzer as EditArmatureAnalyzer
    from ...common.predict_analyzers import MeshShapeAnalyzer as MeshShapeAnalyzer
    from ...common.predict_analyzers import MeshIntersectionAnalyzer as MeshIntersectionAnalyzer
    from ...common.predict_analyzers import levenshtein_distance as levenshtein_distance
    from ...common.predict_analyzers import strip_common_affixes as strip_common_affixes

ORDER = -90

NATIVE_AVAILABLE: bool = False


def register() -> None:
    global NATIVE_AVAILABLE

    # Other groups import `NATIVE_AVAILABLE` by name, so it keeps a constant's name although registration sets it.
    NATIVE_AVAILABLE = load_into(globals())  # pyright: ignore[reportConstantRedefinition]
