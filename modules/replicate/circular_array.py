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


from typing import cast
from math import radians
from collections.abc import Sequence
from bpy.types import Context, Modifier, NodesModifier, Object

from ...common.shortcuts import describe
from ..core.property_static import Static
from ..core.property_toggle import Toggle
from ..core.property_numeric import Numeric
from ..lib.assets import add_nodes_modifier
from ..core.base_modal_operator_modifier import ModifierKind
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ...common.node_groups import get_node_input, set_node_input, socket_identifier
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator
from ...common.polling import (
    SELECTED_MESHES, ctx_active_object, ctx_has_at_most_selected, ctx_has_at_least_selected, ctx_selected_objects,
    poll_with_message,
)


class OBJECT_OT_relay_circular_array(ModifierModalOperator):
    bl_idname = "object.relay_circular_array"
    bl_label = "Circular Array"
    bl_description = describe("Add a circular array modifier to the selected object")

    recall_modifier_type = "NODES"
    MODIFIER_KIND = ModifierKind.NODES
    NODE_GROUP = "Relay.CircularArray"
    RECALL_NOUN = "circular array"
    CREATE_NOUN = "a circular array modifier"

    target_object = None

    OFFSET_MODES = {"Radius": 0, "Object": 1}

    overlay_properties = {
        "offset_mode": Static(
            "Offset Mode", "Radius",
            description=f"Set by the initial selection ({', '.join(OFFSET_MODES)})",
        ),
        "target": Static(
            "Target Object", "None",
            description="The object that each copy orbits around",
            visible_when=lambda values: values["offset_mode"] == "Object",
        ),
        "radius": Numeric(
            "Radius", 1.0,
            step=0.1, fine_step=0.05, min=0.0, unit="LENGTH",
            visible_when=lambda values: values["offset_mode"] == "Radius",
        ),
        "count": Numeric("Count", 6, step=1, fine_step=1, min=3, mouse_stepped=True, integer=True),
        "delta_z_rotation": Numeric(
            "Delta Z Rotation", radians(0.0),
            step=radians(15.0), fine_step=radians(1.0), min=radians(-180.0), max=radians(180.0),
            wrap=True, unit="ANGLE",
        ),
        "orbit_rotation": Toggle("Orbit Rotation", True, description="Rotate each copy to face the orbit point"),
    }

    DEFAULT_ACTIVE_PROPERTY = ("radius", "count")

    MODIFIER_FIELDS = {
        "count": "Count",
        "radius": "Radius",
        "orbit_rotation": "Orbit Rotation",
        "delta_z_rotation": "Delta Z Rotation",
    }

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(
            cls, context, *SELECTED_MESHES,
            ((ctx_has_at_most_selected, 2), "Select at most two objects"),
        )

    def _create_modifier(self, obj: Object) -> NodesModifier:
        modifier = add_nodes_modifier(obj, self.NODE_GROUP)
        self._write_offset_mode(modifier)

        return modifier

    def _modifier_targets(self, context: Context) -> Sequence[Object]:
        selected_objects = ctx_selected_objects(context)

        if self.target_object is None:
            return selected_objects

        return [obj for obj in selected_objects if obj is not self.target_object]

    def _on_invoke(self, context: Context) -> None:
        self.target_object = None

        if not self.recall_mode:
            self._resolve_target_object(context)

        super()._on_invoke(context)

    # If two objects are selected, the array goes around the active object, which does not get a modifier
    # itself. With a single object there is nothing to go around, so the copies are offset by a radius instead.
    def _resolve_target_object(self, context: Context) -> None:
        if not ctx_has_at_least_selected(context, 2):
            return

        self.target_object = ctx_active_object(context)

        self._set_property_value("offset_mode", "Object")
        self._set_property_value("target", self.target_object.name)

    # The recalled modifier's offset mode decides which properties are visible,
    # so it is read first, and the base class then reads only the visible fields.
    def _read_modifier(self, modifier: Modifier) -> None:
        self._read_offset_mode(cast(NodesModifier, modifier))

        super()._read_modifier(modifier)

    # The selection decides the offset mode and the target object, and neither is an overlay
    # property or in `MODIFIER_FIELDS`, so these methods read and write their sockets directly.
    def _read_offset_mode(self, modifier: NodesModifier) -> None:
        mode = get_node_input(modifier, socket_identifier(modifier, "Offset Mode"))

        if mode != self.OFFSET_MODES["Object"]:
            return

        target = get_node_input(modifier, socket_identifier(modifier, "Target Object"))

        self._set_property_value("offset_mode", "Object")
        self._set_property_value("target", target.name if target is not None else "None")

    def _write_offset_mode(self, modifier: NodesModifier) -> None:
        mode = self.OFFSET_MODES[self._get_property_value("offset_mode")]

        set_node_input(modifier, socket_identifier(modifier, "Offset Mode"), mode)

        if self.target_object is not None:
            set_node_input(modifier, socket_identifier(modifier, "Target Object"), self.target_object)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_circular_array)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_circular_array)
