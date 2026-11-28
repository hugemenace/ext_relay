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


from typing import Any
from bpy.types import Context, Event, Object

from ..core.property_static import Static
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ...common.shortcuts import Key, describe
from ...common.operators import OperatorResult
from ..config import attributes as attribute_config
from ..core.property_options_list import OptionsList
from ...common.polling import SINGLE_EDIT_MESH, poll_with_message
from ...common.meshes import get_object_mesh, has_selected_elements
from ..core.base_modal_operator import BaseModalOperator, register_modal_operator, unregister_modal_operator
from ...common.attributes import (
    LAYER_TYPES, ZERO_VALUES, active_domain, attribute_base_name, create_attribute, domain_for_rna,
    read_attribute_selected, remove_attribute, reset_attribute_selected, restore_attribute, snapshot_attribute,
    write_attribute, write_attribute_selected,
)


PLACEHOLDER_NAME = "Relay_Attribute"

INSTANT_TYPE = "FLOAT"
INSTANT_VALUE = 1.0

# Each data type has its own value and default properties, because each type steps
# and formats differently. The slot name is the suffix of both property keys.
TYPE_SLOTS = {
    "FLOAT": "float",
    "INT": "integer",
    "BOOLEAN": "boolean",
}


class MESH_OT_relay_mesh_attribute(BaseModalOperator):
    bl_idname = "mesh.relay_mesh_attribute"
    bl_label = "Mesh Attribute"
    bl_description = describe("Create an attribute on the selected mesh elements")

    SUPPORTS_RECALL = True

    overlay_properties = {
        "name": Static(
            "Name", PLACEHOLDER_NAME,
            description="Automatically generated attribute name",
        ),
        "type": OptionsList("Type", {"Float": "FLOAT", "Integer": "INT", "Boolean": "BOOLEAN"}),
        "value_float": Numeric(
            "Value", 1.0,
            min=0.0,
            visible_when=lambda values: values["type"] == "FLOAT",
        ),
        "value_integer": Numeric(
            "Value", 1,
            step=1, fine_step=1, min=0, mouse_stepped=True, integer=True,
            visible_when=lambda values: values["type"] == "INT",
        ),
        "value_boolean": Toggle(
            "Value", True,
            visible_when=lambda values: values["type"] == "BOOLEAN",
        ),
        "default_float": Numeric(
            "Default", 0.0,
            min=0.0,
            visible_when=lambda values: values["type"] == "FLOAT",
        ),
        "default_integer": Numeric(
            "Default", 0,
            step=1, fine_step=1, min=0, mouse_stepped=True, integer=True,
            visible_when=lambda values: values["type"] == "INT",
        ),
        "default_boolean": Toggle(
            "Default", False,
            visible_when=lambda values: values["type"] == "BOOLEAN",
        ),
    }

    DEFAULT_ACTIVE_PROPERTY = "type"

    VALUE_KEYS = {data_type: f"value_{slot}" for data_type, slot in TYPE_SLOTS.items()}

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.recall_mode:
            return describe(
                "Recall this attribute",
                (
                    (Key.CTRL, "Delete this attribute"),
                    (Key.ALT, "Reset this attribute on the selected elements"),
                    (Key.SHIFT, "Override a mixed selection and use the highest value"),
                ),
            )

        elements = active_domain().plural.lower()

        return describe(
            f"Interactively create an attribute on the selected {elements}",
            ((Key.ALT, f"Instantly create a float attribute with a value of {INSTANT_VALUE}"),),
        )

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        obj = context.edit_object
        assert obj is not None

        if self.recall_mode:
            return super().invoke(context, event)

        domain = active_domain()
        self.sequence = domain.sequence
        self.base_name = attribute_base_name(domain, attribute_config.ATTRIBUTE_PREFIX)

        if not has_selected_elements(obj, self.sequence):
            self.report({"WARNING"}, f"Select at least one {domain.label.lower()}")

            return {"CANCELLED"}

        if event.alt:
            return self._apply_instant(obj)

        return super().invoke(context, event)

    def _apply_instant(self, obj: Object) -> OperatorResult:
        name = create_attribute(obj, self.sequence, self.base_name, INSTANT_TYPE)
        write_attribute(obj, self.sequence, name, INSTANT_TYPE, INSTANT_VALUE, ZERO_VALUES[INSTANT_TYPE])

        self.report({"INFO"}, f'Created attribute "{name}"')

        return {"FINISHED"}

    def _reset_selected(self, obj: Object) -> OperatorResult:
        reset_attribute_selected(obj, self.sequence, self.attribute_name, self.attribute_type)

        self.report({"INFO"}, f"Reset the selected elements on the attribute: {self.attribute_name}")

        return {"FINISHED"}

    def _resolve_recalled_attribute(self, obj: Object) -> tuple[str, str] | None:
        attribute = get_object_mesh(obj).attributes.get(self.attribute_name)

        if attribute is None or attribute.data_type not in LAYER_TYPES:
            return None

        domain = domain_for_rna(attribute.domain)

        if domain is None:
            return None

        return domain.sequence, attribute.data_type

    def _recall_invoke_guard(self, context: Context, event: Event) -> OperatorResult | None:
        obj = context.edit_object
        assert obj is not None

        resolved = self._resolve_recalled_attribute(obj)

        if resolved is None:
            self.report({"WARNING"}, "The attribute to recall could not be found")

            return {"CANCELLED"}

        self.sequence, self.attribute_type = resolved

        if event.ctrl:
            remove_attribute(obj, self.sequence, self.attribute_name, self.attribute_type)
            self.report({"INFO"}, f"Deleted the attribute: {self.attribute_name}")

            return {"FINISHED"}

        if not has_selected_elements(obj, self.sequence):
            self.report({"WARNING"}, "Select at least one element")

            return {"CANCELLED"}

        if event.alt:
            return self._reset_selected(obj)

        self.selected_values = read_attribute_selected(obj, self.sequence, self.attribute_name, self.attribute_type)

        if not event.shift and len(set(self.selected_values)) > 1:
            self.report({"WARNING"}, "The selected elements have different values (hold Shift to override)")

            return {"CANCELLED"}

        return None

    def _recall_status_name(self) -> str | None:
        return "Attribute"

    def _active_data_type(self) -> str:
        return self._get_property_value("type")

    def _active_property(self, slot: str) -> Any:
        return self._get_property_value(f"{slot}_{TYPE_SLOTS[self._active_data_type()]}")

    # A recall edits an existing attribute whose type is already set, so the type and default properties do not apply.
    # Every property except the name and the value is removed before `invoke` reads which properties are visible.
    def _narrow_to_recalled_value(self) -> None:
        value_key = self.VALUE_KEYS[self.attribute_type]

        for key in list(self.properties_state):
            if key not in ("name", value_key):
                self.properties_state.pop(key)

        # The value property's `visible_when` reads the type property, which was
        # just removed, so the gate is cleared to keep the value always visible.
        self.properties_state[value_key].visible_when = None

    def _on_invoke(self, context: Context) -> None:
        self.obj = context.edit_object
        assert self.obj is not None

        if self.recall_mode:
            self._narrow_to_recalled_value()
            self._set_property_value("name", self.attribute_name)
            self.recall_snapshot = snapshot_attribute(self.obj, self.sequence, self.attribute_name, self.attribute_type)

            if self.selected_values:
                self.set_resolved_value(self.VALUE_KEYS[self.attribute_type], max(self.selected_values))

            return

        self.attribute_type = self._active_data_type()
        self.attribute_name = create_attribute(self.obj, self.sequence, self.base_name, self.attribute_type)
        self._set_property_value("name", self.attribute_name)

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        assert self.obj is not None

        if self.recall_mode:
            value = self._get_property_value(self.VALUE_KEYS[self.attribute_type])
            write_attribute_selected(self.obj, self.sequence, self.attribute_name, self.attribute_type, value)

            return

        if "type" in changed:
            remove_attribute(self.obj, self.sequence, self.attribute_name, self.attribute_type)
            self.attribute_type = self._active_data_type()
            self.attribute_name = create_attribute(self.obj, self.sequence, self.base_name, self.attribute_type)
            self._set_property_value("name", self.attribute_name)

        write_attribute(
            self.obj,
            self.sequence,
            self.attribute_name,
            self.attribute_type,
            self._active_property("value"),
            self._active_property("default"),
        )

    def _on_cancel(self, context: Context) -> None:
        assert self.obj is not None

        if self.recall_mode:
            restore_attribute(self.obj, self.sequence, self.attribute_name, self.attribute_type, self.recall_snapshot)

            return

        remove_attribute(self.obj, self.sequence, self.attribute_name, self.attribute_type)


def register() -> None:
    register_modal_operator(MESH_OT_relay_mesh_attribute)


def unregister() -> None:
    unregister_modal_operator(MESH_OT_relay_mesh_attribute)
