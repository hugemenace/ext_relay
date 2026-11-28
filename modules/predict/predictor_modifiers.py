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


from bpy.types import Object, Context, Depsgraph

from .relay_tokens import MODIFIERS
from ...common.meshes import evaluated_mesh
from ..lib.shading import has_smooth_by_angle
from ...common.predict_engine import PredictorBase, PredictionMetadata
from ...common.modifiers import has_modifier, is_weighted_normal_modifier


# Smooth By Angle and Weighted Normals only add their modifier to the selected meshes without one, so each
# is predicted if any selected mesh would get one. Both tools need every selected object to be a mesh.
class ModifierPredictor(PredictorBase):
    families = frozenset({"MODIFIERS"})

    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        selected = metadata["selected_objects"]

        if not selected or any(obj.type != "MESH" for obj in selected):
            return

        depsgraph = context.evaluated_depsgraph_get()
        objects_smoothed = list(zip(selected, [has_smooth_by_angle(obj) for obj in selected], strict=True))

        if any(not smooth and _has_faces(obj, depsgraph) for obj, smooth in objects_smoothed):
            self._store_tokens([MODIFIERS.SMOOTH_BY_ANGLE_MISSING])
        if any(smooth and not has_modifier(obj, is_weighted_normal_modifier) for obj, smooth in objects_smoothed):
            self._store_tokens([MODIFIERS.WEIGHTED_NORMAL_MISSING])


# Smoothing only changes how faces are shaded, so a mesh with only edges, such as a path, has nothing to
# smooth. The faces are counted with the modifiers applied, so a path that a modifier extrudes into faces does.
def _has_faces(obj: Object, depsgraph: Depsgraph) -> bool:
    mesh = evaluated_mesh(depsgraph, obj)

    return mesh is not None and len(mesh.polygons) > 0
