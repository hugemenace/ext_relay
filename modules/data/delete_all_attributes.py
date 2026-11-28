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
from bpy.props import EnumProperty

from ...common.shortcuts import describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import SINGLE_EDIT_MESH, ctx_edit_object, poll_with_message
from ...common.attributes import (
    DELETABLE_LAYER_TYPES, DOMAINS, Domain, domain_attributes, domain_for_rna, remove_attribute,
)


# The domain items use the RNA identifiers from `DOMAINS`, so a chosen item
# can be matched against the domains directly. `ALL` covers every domain.
DOMAIN_ITEMS = (
    ("ALL", "All", "Delete the attributes on every domain"),
    *(
        (domain.rna, domain.label, f"Delete the attributes on the {domain.label.lower()} domain")
        for domain in DOMAINS
    ),
)


class MESH_OT_relay_delete_all_attributes(BaseOperator):
    bl_idname = "mesh.relay_delete_all_attributes"
    bl_label = "Delete All Attributes"
    bl_description = describe("Delete every attribute on the mesh")

    domain: EnumProperty(
        name="Domain",
        items=DOMAIN_ITEMS,
        default="ALL",
        options={"HIDDEN"}
    )

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        domain = domain_for_rna(properties.domain)

        if domain is None:
            return cls.bl_description

        return describe(f"Delete every attribute on the {domain.label.lower()} domain")

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

    def _target_domains(self) -> tuple[Domain, ...]:
        if self.domain == "ALL":
            return DOMAINS

        domain = domain_for_rna(self.domain)

        return (domain,) if domain is not None else ()

    def execute(self, context: Context) -> OperatorResult:
        obj = ctx_edit_object(context)

        # Removing a layer invalidates the collection that is being looped over, so the names are collected first.
        attributes = [
            (domain, attribute.name, attribute.data_type)
            for domain in self._target_domains()
            for attribute in domain_attributes(obj, domain.rna)
        ]

        # `bmesh` has no layer for some attribute types, so those attributes cannot be deleted in edit mode.
        deletable = [entry for entry in attributes if entry[2] in DELETABLE_LAYER_TYPES]

        if not deletable:
            self.report({"WARNING"}, "No attributes to delete")

            return {"CANCELLED"}

        for domain, name, data_type in deletable:
            remove_attribute(obj, domain.sequence, name, data_type)

        skipped = len(attributes) - len(deletable)
        suffix = f" ({skipped} could not be deleted in edit mode)" if skipped else ""

        self.report({"INFO"}, f"Deleted {len(deletable)} attribute(s){suffix}")

        return {"FINISHED"}


def register() -> None:
    bpy.utils.register_class(MESH_OT_relay_delete_all_attributes)


def unregister() -> None:
    bpy.utils.unregister_class(MESH_OT_relay_delete_all_attributes)
