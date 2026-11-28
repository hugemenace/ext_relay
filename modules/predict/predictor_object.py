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


from bpy.types import Context

from ...common.predict_tokens import OBJECTS, SELECTION
from ...common.predict_engine import PredictorBase, PredictionMetadata


# Reads only what Blender already lists, so it needs no native module. `SELECTION.NONE` is also produced in
# an empty scene, where creating the first object is the likeliest next step. `SELECTION.SINGLE` and
# `SELECTION.PAIR` are for tools that take at most two objects. `OBJECTS.TARGET_IS_TYPE_MESH` means the
# active object is selected and is a mesh, because the engine only gives an active object that is selected.
class ObjectPredictor(PredictorBase):
    families = frozenset({"SELECTION", "OBJECTS"})

    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        selection = {0: SELECTION.NONE, 1: SELECTION.SINGLE, 2: SELECTION.PAIR}.get(len(metadata["selected_objects"]))
        active = metadata["active_object"]

        if selection is not None:
            self._store_tokens([selection])
        if active is not None and active.type == "MESH":
            self._store_tokens([OBJECTS.TARGET_IS_TYPE_MESH])
