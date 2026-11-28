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

from .. import native
from ...common.meshes import evaluated_mesh
from ...common.mesh_arrays import topology_arrays
from ...common.predict_engine import PredictorBase, PredictionMetadata


# Each selected mesh is read with its modifiers applied, because Relay's tools add modifiers,
# and the next tool depends on the shape those modifiers give. If any selected object is not a
# mesh, no shape is predicted, because every tool that the shape tokens predict needs meshes.
class ShapePredictor(PredictorBase):
    families = frozenset({"SHAPE"})

    def available(self) -> bool:
        return native.NATIVE_AVAILABLE

    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        selected = metadata["selected_objects"]

        if not selected or any(obj.type != "MESH" for obj in selected):
            return

        analyzer = native.MeshShapeAnalyzer()
        depsgraph = context.evaluated_depsgraph_get()

        for obj in selected:
            mesh = evaluated_mesh(depsgraph, obj)

            # If the evaluated data is not a `Mesh`, there is no shape to predict from.
            if mesh is None:
                return

            analyzer.add_mesh(*topology_arrays(mesh), len(mesh.polygons))

        self._store_tokens(analyzer.analyze())
