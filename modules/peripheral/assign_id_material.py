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

from typing import Any
from bpy.types import Context

from ...common.shortcuts import describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ..lib.id_materials import get_or_create_id_material
from ..config.id_materials import ID_MATERIALS, ID_MATERIALS_BY_KEY, IdMaterial
from ...common.materials import assign_face_material, assign_object_material, has_material_slots
from ...common.polling import (
    SELECTED_MESHES, SINGLE_EDIT_MESH, ctx_edit_object, ctx_is_edit_mesh_mode, ctx_selected_objects, poll_with_message,
)


class OBJECT_OT_relay_assign_id_material(BaseOperator):
    bl_idname = "object.relay_assign_id_material"
    bl_label = "Assign ID Material"
    bl_description = describe("Assign a flat ID material to the selection")

    color: bpy.props.EnumProperty(
        name="Color",
        items=[
            (material.key, material.label, f"Assign the {material.label.lower()} ID material")
            for material in ID_MATERIALS
        ],
        default=ID_MATERIALS[0].key,
        options={"HIDDEN"}
    )

    @classmethod
    def poll(cls, context: Context) -> bool:
        if ctx_is_edit_mesh_mode(context):
            return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

        return poll_with_message(cls, context, *SELECTED_MESHES)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        id_material = ID_MATERIALS_BY_KEY.get(properties.color)

        if id_material is None:
            return cls.bl_description

        return describe(f"Assign the {id_material.label.lower()} ID material to the selection")

    def execute(self, context: Context) -> OperatorResult:
        id_material = ID_MATERIALS_BY_KEY[self.color]

        if ctx_is_edit_mesh_mode(context):
            return self._assign_to_faces(context, id_material)

        return self._assign_to_objects(context, id_material)

    def _assign_to_objects(self, context: Context, id_material: IdMaterial) -> OperatorResult:
        objects = ctx_selected_objects(context)

        if not objects:
            return {"CANCELLED"}

        material = get_or_create_id_material(id_material)

        for obj in objects:
            assign_object_material(obj, material)

        self.report({"INFO"}, f"Assigned {id_material.material_name} to {len(objects)} object(s)")

        return {"FINISHED"}

    def _assign_to_faces(self, context: Context, id_material: IdMaterial) -> OperatorResult:
        obj = ctx_edit_object(context)

        if not has_material_slots(obj):
            self.report({"ERROR"}, "Assign an object-wide material before assigning one to faces")

            return {"CANCELLED"}

        assigned = assign_face_material(obj, get_or_create_id_material(id_material))

        if not assigned:
            self.report({"ERROR"}, "Select at least one face")

            return {"CANCELLED"}

        self.report({"INFO"}, f"Assigned {id_material.material_name} to {assigned} face(s)")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_assign_id_material)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_assign_id_material)
