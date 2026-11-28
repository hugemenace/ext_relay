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


import numpy as np

from numpy.typing import NDArray
from bpy.types import Object, Context, Depsgraph

from .. import native
from ...common.meshes import evaluated_mesh
from ...common.mesh_arrays import face_starts, topology_arrays
from ...common.predict_engine import PredictorBase, PredictionMetadata


# The positions in the object's own space, each corner's vertex, each face's first corner, and the world matrix.
Faces = tuple[NDArray[np.float32], NDArray[np.int32], NDArray[np.int32], NDArray[np.float64]]


# Relay's booleans add one boolean to the active object for each other selected
# object, so each other selected mesh must meet the active mesh. Each mesh is read
# with its modifiers applied, and placed by its world matrix, as the boolean sees it.
class IntersectionPredictor(PredictorBase):
    families = frozenset({"INTERSECTION"})

    def available(self) -> bool:
        return native.NATIVE_AVAILABLE

    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        selected = metadata["selected_objects"]
        active = metadata["active_object"]

        if len(selected) < 2 or active is None or any(obj.type != "MESH" for obj in selected):
            return

        depsgraph = context.evaluated_depsgraph_get()
        analyzer = native.MeshIntersectionAnalyzer()
        active_faces = _faces(active, depsgraph)

        if active_faces is None:
            return

        analyzer.set_active(*active_faces)

        for obj in selected:
            if obj is active:
                continue

            faces = _faces(obj, depsgraph)

            if faces is None:
                return

            analyzer.add_mesh(*faces)

        self._store_tokens(analyzer.analyze())


# If the evaluated data is not a `Mesh`, there are no faces to test.
def _faces(obj: Object, depsgraph: Depsgraph) -> Faces | None:
    mesh = evaluated_mesh(depsgraph, obj)

    if mesh is None:
        return None

    topology = topology_arrays(mesh)
    matrix = np.array(obj.matrix_world, dtype=np.float64).ravel()

    return topology.positions, topology.corner_verts, face_starts(mesh), matrix
