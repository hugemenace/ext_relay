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


import enum

from typing import Any
from bpy.types import bpy_prop_array
from bpy.types import Mesh, Modifier, NodesModifier, Object

from .base_modal_operator_protocol import MixinBase
from ...common.node_groups import get_node_input, set_node_input, socket_identifiers


# A native modifier's fields are attributes, but a Geometry Nodes modifier's
# fields are sockets, so each kind is read and written differently.
class ModifierKind(enum.Enum):
    NATIVE = "native"
    NODES = "nodes"


class ModifierFieldsMixin(MixinBase):
    # For a native modifier, `MODIFIER_FIELDS` already holds attribute names. For a Geometry Nodes
    # modifier it holds socket names, which are mapped to socket identifiers once the node group exists.
    def _resolve_modifier_fields(self, modifier: NodesModifier | None) -> None:
        if self.MODIFIER_KIND == ModifierKind.NODES:
            assert modifier is not None
            assert modifier.node_group is not None

            names = socket_identifiers(modifier.node_group)
            self.modifier_fields = {key: names[label] for key, label in self.MODIFIER_FIELDS.items()}
        else:
            self.modifier_fields = dict(self.MODIFIER_FIELDS)

    def _read_field(self, modifier: Modifier, field: str) -> Any:
        if self.MODIFIER_KIND == ModifierKind.NODES:
            return get_node_input(modifier, field)

        value = getattr(modifier, field)

        # A vector or boolean array field is read as a `bpy_prop_array`, which refers to the live
        # values, so it is copied to a tuple to keep a snapshot from changing with the modifier.
        if isinstance(value, bpy_prop_array):
            return tuple(value)

        return value

    def _write_field(self, modifier: Modifier, field: str, value: Any) -> None:
        if self.MODIFIER_KIND == ModifierKind.NODES:
            set_node_input(modifier, field, value)
        else:
            setattr(modifier, field, value)

    def _read_modifier(self, modifier: Modifier) -> None:
        # The ungated fields are read first, because they decide which gated fields are
        # visible. Then only the gated fields that are visible with those values are read.
        for key, field in self.modifier_fields.items():
            if not self.properties_state[key].is_gated():
                self.set_resolved_value(key, self._read_field(modifier, field))

        visible = set(self._visible_property_keys())

        for key, field in self.modifier_fields.items():
            if key in visible and self.properties_state[key].is_gated():
                self.set_resolved_value(key, self._read_field(modifier, field))

        # This assumes that only ungated fields decide visibility. If a gated field changed which
        # fields are visible, the recall would read the wrong fields, so this raises an error instead.
        if visible != set(self._visible_property_keys()):
            raise RuntimeError("a gated field drives visibility")

    def _write_modifier(self, modifier: Modifier) -> None:
        visible = set(self._visible_property_keys())

        for key, field in self.modifier_fields.items():
            if key in visible:
                self._write_field(modifier, field, self._get_property_value(key))

        self._flush_modifier(modifier)

    # Setting a native modifier's property tags it for re-evaluation, but setting a Geometry Nodes input
    # by its identifier does not. The object is tagged by hand so that the geometry and the UI update.
    def _flush_modifier(self, modifier: Modifier) -> None:
        if self.MODIFIER_KIND != ModifierKind.NODES:
            return

        assert isinstance(modifier.id_data, Object)
        assert isinstance(modifier.id_data.data, Mesh)

        modifier.id_data.update_tag()
        modifier.id_data.data.update()

    def _snapshot_modifier(self, modifier: Modifier) -> dict[str, Any]:
        return {field: self._read_field(modifier, field) for field in self.modifier_fields.values()}

    def _restore_modifier(self, modifier: Modifier, snapshot: dict[str, Any]) -> None:
        for field, value in snapshot.items():
            self._write_field(modifier, field, value)

        self._flush_modifier(modifier)
