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
from collections.abc import Sequence
from bpy.types import Context, Event, Modifier, NodesModifier, Object

from ...common.shortcuts import Key, describe
from ...common.operators import OperatorResult
from .base_modal_operator import BaseModalOperator
from .base_modal_operator_modifier import ModifierKind
from ..config import node_groups as node_groups_config
from ...common.modifiers import PlacementRule, move_modifier_to_index, move_modifier_to_last, remove_modifier
from ...common.polling import (
    SELECTED_MESHES, ctx_active_object, ctx_is_edit_mesh_mode, ctx_selected_objects, poll_with_message,
)


class ModifierModalOperator(BaseModalOperator):
    RECALL_NOUN = "modifier"
    CREATE_NOUN = "a modifier"
    NODE_GROUP = None
    SUPPORTS_RECALL = True
    EXTRA_SNAPSHOT_FIELDS = ()
    SMART_PLACEMENT_RULES: tuple[PlacementRule, ...] = ()

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.recall_mode:
            return describe(
                f"Recall this {cls.RECALL_NOUN} modifier",
                ((Key.CTRL, "Delete this modifier"),),
            )

        return cls.bl_description

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_MESHES)

    # A native modifier is matched by `recall_modifier_type` alone, so any candidate is accepted. Every Geometry
    # Nodes modifier has the same type, so those operators also match the asset tag on the modifier's node group.
    @classmethod
    def can_be_recalled(cls, modifier: Modifier, properties: dict[str, Any]) -> bool:
        if cls.NODE_GROUP is None:
            return True

        assert isinstance(modifier, NodesModifier)
        group = modifier.node_group

        return group is not None and (group.get(node_groups_config.ASSET_KEY) or {}).get("name") == cls.NODE_GROUP

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if not self.recall_mode and ctx_is_edit_mesh_mode(context):
            self.report({"WARNING"}, f"Creating {self.CREATE_NOUN} is only available in object mode")

            return {"CANCELLED"}

        return super().invoke(context, event)

    def _create_modifier(self, obj: Object) -> Modifier:
        raise NotImplementedError

    def _modifier_targets(self, context: Context) -> Sequence[Object]:
        return ctx_selected_objects(context)

    # Each modifier is added to `created_modifiers` as soon as it is
    # made, so if one fails, the ones before it can still be removed.
    def _create_modifiers(self, context: Context) -> None:
        for target in self._modifier_targets(context):
            self.created_modifiers.append((target, self._create_modifier(target)))

    def _on_invoke(self, context: Context) -> None:
        if self.recall_mode:
            modifier = self._resolve_recalled_modifier(ctx_active_object(context))

            if modifier is None:
                raise RuntimeError("the modifier to recall could not be resolved")

            self.recall_object = context.active_object
            self.recall_modifier = modifier

            if self.MODIFIER_KIND == ModifierKind.NODES:
                assert isinstance(modifier, NodesModifier)
                self._resolve_modifier_fields(modifier)

            # Smart placement only applies to a new modifier, and a recall edits an existing one in
            # place, so the toggle is removed before `invoke` reads which properties are visible.
            self.properties_state.pop("smart_placement", None)

            self.recall_snapshot = self._snapshot_modifier(modifier)
            self._read_modifier(modifier)

            return

        self.created_modifiers = []
        self._create_modifiers(context)

        if self.MODIFIER_KIND == ModifierKind.NODES:
            self._resolve_modifier_fields(self.created_modifiers[0][1])

        self._sync_smart_placement()

    def _live_modifiers(self) -> list[Modifier]:
        if self.recall_modifier is not None:
            return [self.recall_modifier]

        return [modifier for _, modifier in self.created_modifiers]

    def _modified_objects(self) -> list[Object]:
        if self.recall_object is not None:
            return [self.recall_object]

        return [target for target, _modifier in self.created_modifiers]

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        if not self.recall_mode and "smart_placement" in changed:
            self._sync_smart_placement()

        for modifier in self._live_modifiers():
            self._write_modifier(modifier)

    def _smart_placement_index(self, obj: Object, modifier: Modifier) -> int | None:
        for rule in self.SMART_PLACEMENT_RULES:
            index = rule(obj, modifier)

            if index is not None:
                return index

        return None

    def _sync_smart_placement(self) -> None:
        if not self.SMART_PLACEMENT_RULES or "smart_placement" not in self.properties_state:
            return

        enabled = self._get_property_value("smart_placement")

        for target, modifier in self.created_modifiers:
            if enabled:
                index = self._smart_placement_index(target, modifier)

                if index is not None:
                    move_modifier_to_index(modifier, index)
            else:
                move_modifier_to_last(modifier)

    def _on_cancel(self, context: Context) -> None:
        if self.recall_mode:
            if self.recall_modifier is not None:
                self._restore_modifier(self.recall_modifier, self.recall_snapshot)

            return

        for _target, modifier in self.created_modifiers:
            remove_modifier(modifier)

    # Some operators also set native fields outside `MODIFIER_FIELDS`, such as the bevels'
    # limit method, so those fields are added to the snapshot for a cancel to restore.
    def _snapshot_modifier(self, modifier: Modifier) -> dict[str, Any]:
        snapshot = super()._snapshot_modifier(modifier)

        for field in self.EXTRA_SNAPSHOT_FIELDS:
            snapshot[field] = self._read_field(modifier, field)

        return snapshot
