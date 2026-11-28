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

from bpy.types import Attribute, Context, Object, VertexGroup

from ... import HOST
from .shared import draw_operator
from ...common.ui import menu_title
from ..core.recall import recall_entries_for
from ..core.operator_registry import OperatorRow, operator_item
from ...common.attributes import LAYER_TYPES, Domain, active_domain, domain_attributes, mesh_attributes
from ...common.polling import (
    ctx_active_object, ctx_any_selected_object_has_modifiers, ctx_edit_object, ctx_has_at_least_selected,
    ctx_has_strict_single_selected_object, ctx_is_edit_mesh_mode, ctx_is_object_mode,
)


# The attribute operator edits values through `bmesh` layers, so only attribute types with a layer can be recalled.
def attribute_is_recallable(attribute: Attribute) -> bool:
    return attribute.data_type in LAYER_TYPES


def attribute_row(attribute: Attribute) -> OperatorRow:
    if attribute_is_recallable(attribute):
        properties = {"recall_mode": True, "attribute_name": attribute.name}

        return OperatorRow("mesh.relay_mesh_attribute", attribute.name, "LINKED", properties)

    return OperatorRow("mesh.relay_delete_attribute", attribute.name, "UNLINKED", {"attribute_name": attribute.name})


def vertex_group_row(group: VertexGroup) -> OperatorRow:
    properties = {"recall_mode": True, "vertex_group_name": group.name}

    return OperatorRow("mesh.relay_vertex_group", group.name, "GROUP_VERTEX", properties)


# Vertex groups only hold weights for vertices, so they are only
# listed in the vertex domain, next to the vertex attributes.
def data_entry_rows(obj: Object, domain: Domain, attributes: list[Attribute]) -> list[OperatorRow]:
    rows = [attribute_row(attribute) for attribute in attributes]

    if domain.sequence == "verts":
        rows.extend(vertex_group_row(group) for group in obj.vertex_groups)

    return sorted(rows, key=lambda row: row.label.lower())


class RELAY_MT_modify(bpy.types.Menu):
    bl_idname = "RELAY_MT_modify"
    bl_label = menu_title(HOST, "Modify")

    # Attributes belong to a domain, so the list follows the active select mode. Edge marks are not attributes and
    # can be edited in any select mode, so they are drawn outside the list, even if the domain has no attributes.
    def _draw_edit_mode(self, context: Context) -> None:
        assert self.layout is not None

        self.layout.operator_context = "INVOKE_DEFAULT"

        obj = ctx_edit_object(context)
        domain = active_domain()
        attributes = domain_attributes(obj, domain.rna)
        rows = data_entry_rows(obj, domain, attributes)

        if rows:
            for row in rows:
                draw_operator(self.layout, row)

            self.layout.separator()

        if domain.sequence == "verts" and obj.vertex_groups:
            draw_operator(self.layout, operator_item("delete_all_vertex_groups"))

        if attributes:
            draw_operator(self.layout, operator_item("delete_domain_attributes"))

        if mesh_attributes(obj):
            draw_operator(self.layout, operator_item("delete_all_attributes"))
            self.layout.separator()

        self.layout.operator("mesh.relay_clear_edge_marks", text="Clear All Edge Marks", icon="MOD_EDGESPLIT")

    def _draw_recall_entries(self, context: Context) -> None:
        assert self.layout is not None

        for modifier in ctx_active_object(context).modifiers:
            entries = recall_entries_for(modifier)

            if entries:
                for entry in entries:
                    draw_operator(self.layout, OperatorRow(entry.idname, entry.label, "LINKED", entry.properties))
                continue

            row = self.layout.operator("object.relay_delete_modifier", text=modifier.name, icon="UNLINKED")
            row.modifier_name = modifier.name

    def _draw_object_mode(self, context: Context) -> None:
        assert self.layout is not None

        if not ctx_is_object_mode(context):
            self.layout.label(text="Modify requires object mode", icon="ERROR")

            return

        if not ctx_has_at_least_selected(context):
            self.layout.label(text="Select an object to modify", icon="ERROR")

            return

        if not ctx_any_selected_object_has_modifiers(context):
            self.layout.label(text="No modifiers present", icon="UNLINKED")

            return

        self.layout.operator_context = "INVOKE_DEFAULT"

        # Recall edits one object's modifier stack, so the recall entries are only shown
        # for a single selected object. The operators below work on every selected object.
        if ctx_has_strict_single_selected_object(context):
            self._draw_recall_entries(context)
            self.layout.separator()

        self.layout.operator("object.relay_apply_all_modifiers", text="Apply All Modifiers", icon="TRIA_DOWN_BAR")
        self.layout.operator(
            "object.relay_toggle_viewport_visibility", text="Toggle Viewport Visibility", icon="RESTRICT_VIEW_OFF"
        )
        self.layout.operator("object.relay_delete_all_modifiers", text="Delete All Modifiers", icon="TRASH")

    def draw(self, context: Context) -> None:
        if ctx_is_edit_mesh_mode(context):
            self._draw_edit_mode(context)

            return

        self._draw_object_mode(context)


def register() -> None:
    bpy.utils.register_class(RELAY_MT_modify)


def unregister() -> None:
    bpy.utils.unregister_class(RELAY_MT_modify)
