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
from bpy.props import StringProperty
from bpy.types import Context, Event

from ...common.meshes import get_object_mesh
from ...common.shortcuts import Key, describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import SINGLE_EDIT_MESH, ctx_edit_object, poll_with_message
from ...common.attributes import DELETABLE_LAYER_TYPES, domain_for_rna, remove_attribute


class MESH_OT_relay_delete_attribute(BaseOperator):
    bl_idname = "mesh.relay_delete_attribute"
    bl_label = "Delete Attribute"
    bl_description = describe("Delete an attribute on the mesh")

    attribute_name: StringProperty(options={"HIDDEN"})

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if not properties.attribute_name:
            return cls.bl_description

        return describe(
            "This attribute can't be recalled",
            ((Key.CTRL, "Delete this attribute"),),
        )

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if not event.ctrl:
            self.report({"INFO"}, "This attribute can't be recalled (hold Ctrl to delete)")

            return {"CANCELLED"}

        return self.execute(context)

    def execute(self, context: Context) -> OperatorResult:
        obj = ctx_edit_object(context)
        attribute = get_object_mesh(obj).attributes.get(self.attribute_name)

        if attribute is None:
            return {"CANCELLED"}

        domain = domain_for_rna(attribute.domain)

        # The RNA attribute collection cannot remove an attribute while the mesh is in edit mode, so attributes are
        # removed through `bmesh`. An attribute type that `bmesh` has no layer for cannot be deleted in edit mode.
        if domain is None or attribute.data_type not in DELETABLE_LAYER_TYPES:
            self.report({"WARNING"}, f"The attribute \"{self.attribute_name}\" can't be deleted in edit mode")

            return {"CANCELLED"}

        remove_attribute(obj, domain.sequence, self.attribute_name, attribute.data_type)

        self.report({"INFO"}, f"Deleted the attribute: {self.attribute_name}")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(MESH_OT_relay_delete_attribute)


def unregister() -> None:
    bpy.utils.unregister_class(MESH_OT_relay_delete_attribute)
