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

from .relay_tokens import BEVEL_LIMITS
from ..bevel.edge_bevel import OBJECT_OT_relay_edge_bevel
from ..bevel.vertex_bevel import OBJECT_OT_relay_vertex_bevel
from ...common.predict_engine import PredictorBase, PredictionMetadata


# Each bevel tool only lists the limits that every selected mesh has, so each is
# predicted if it would list one. Both tools need every selected object to be a mesh.
class BevelLimitPredictor(PredictorBase):
    families = frozenset({"BEVEL_LIMITS"})

    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        selected = metadata["selected_objects"]

        if not selected or any(obj.type != "MESH" for obj in selected):
            return

        if OBJECT_OT_relay_vertex_bevel.has_shared_limit(selected):
            self._store_tokens([BEVEL_LIMITS.SHARED_VERTEX_LIMIT])
        if OBJECT_OT_relay_edge_bevel.has_shared_limit(selected):
            self._store_tokens([BEVEL_LIMITS.SHARED_EDGE_LIMIT])
