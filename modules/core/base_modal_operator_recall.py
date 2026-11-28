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


from typing import Any, cast
from bpy.types import Context, Event, Modifier, Object

from .recall import operator_matches_modifier
from ...common.operators import OperatorResult
from ...common.modifiers import remove_modifier
from .base_modal_operator_protocol import MixinBase
from ...common.polling import ctx_active_object, ctx_has_strict_single_selected_object, ctx_is_object_mode


class RecallMixin(MixinBase):
    def _recall_properties(self) -> dict[str, Any]:
        return {}

    # An operator that recalls something other than a modifier overrides these checks.
    def _recall_invoke_guard(self, context: Context, event: Event) -> OperatorResult | None:
        if not ctx_is_object_mode(context):
            self.report({"WARNING"}, "Recall can only be run in object mode")

            return {"CANCELLED"}

        if not ctx_has_strict_single_selected_object(context):
            self.report({"WARNING"}, "Recall requires exactly one selected object")

            return {"CANCELLED"}

        if event.ctrl:
            return self._delete_recalled_modifier(context)

        if self._resolve_recalled_modifier(ctx_active_object(context)) is None:
            self.report({"WARNING"}, "The modifier to recall could not be found")

            return {"CANCELLED"}

        return None

    def _resolve_recalled_modifier(self, obj: Object) -> Modifier | None:
        modifier = cast(Modifier | None, obj.modifiers.get(self.modifier_name))

        if modifier is None or not operator_matches_modifier(self, modifier, self._recall_properties()):
            return None

        return modifier

    def _delete_recalled_modifier(self, context: Context) -> OperatorResult:
        modifier = self._resolve_recalled_modifier(ctx_active_object(context))

        if modifier is None:
            self.report({"WARNING"}, "The modifier to recall could not be found")

            return {"CANCELLED"}

        self._on_delete(modifier)

        return {"FINISHED"}

    def _on_delete(self, modifier: Modifier) -> None:
        name = modifier.name

        remove_modifier(modifier)

        self.report({"INFO"}, f"Deleted the modifier: {name}")
