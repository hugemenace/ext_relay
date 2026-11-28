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

from bpy.types import ID, Object, Context

from .relay_tokens import DATA
from ...common.predict_engine import PredictorBase, PredictionMetadata


# The collection in `bpy.data` that holds each type of object data, by the data's `id_type`.
DATA_COLLECTIONS = {
    "MESH": "meshes",
    "CURVE": "curves",
    "CURVES": "hair_curves",
    "LIGHT": "lights",
    "CAMERA": "cameras",
    "ARMATURE": "armatures",
    "LATTICE": "lattices",
    "META": "metaballs",
    "GREASEPENCIL": "grease_pencils",
    "GREASEPENCIL_V3": "grease_pencils_v3",
    "SPEAKER": "speakers",
    "LIGHT_PROBE": "lightprobes",
    "VOLUME": "volumes",
    "POINTCLOUD": "pointclouds",
}


# Name Sync renames each selected object's data to the object's name. It is only predicted for
# data the rename would leave matching its object, so the prediction goes once Name Sync has run.
class NamePredictor(PredictorBase):
    families = frozenset({"DATA"})

    def run_predictions(self, context: Context, metadata: PredictionMetadata) -> None:
        if any(_is_syncable(obj) for obj in metadata["selected_objects"]):
            self._store_tokens([DATA.NAME_SYNCABLE])


def _is_syncable(obj: Object) -> bool:
    data = obj.data

    if data is None or data.name == obj.name:
        return False

    # Linked data cannot be renamed. Blender raises if its name is set. The
    # stubs type `library` as never `None`, but it is `None` for local data.
    if data.library is not None:  # pyright: ignore[reportUnnecessaryComparison]
        return False

    # If another data block of the same type already has the name, Blender gives the renamed data a numbered
    # suffix, so it still would not match. Only a local data block takes the name, so a linked one is not counted.
    collection = getattr(bpy.data, DATA_COLLECTIONS.get(data.id_type, ""), None)

    if collection is None or collection.get((obj.name, None)) is not None:
        return False

    # Data shared by several objects can only match one of them. If it already matches
    # one, renaming it to match this object would only leave the other one unmatched.
    return data.users < 2 or data.name not in _user_names(data)


def _user_names(data: ID) -> set[str]:
    return {obj.name for obj in bpy.data.objects if obj.data == data}
