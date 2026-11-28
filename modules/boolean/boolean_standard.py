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

from typing import Any, cast
from bpy.types import BooleanModifier, Context, Event, Modifier, Object

from ..lib.mesh_analysis import MeshAnalysis
from ...common.shortcuts import Key, describe
from ...common.operators import OperatorResult
from ...common.modifiers import add_boolean_modifier
from ..core.property_options_list import OptionsList
from ...common.booleans import boolean_solver_options
from ...common.objects import parent_keeping_transform, remove_object
from ..core.base_modifier_modal_operator import ModifierModalOperator
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator
from ...common.polling import ctx_active_object, ctx_has_at_least_selected, ctx_selected_objects
from ..lib.util_objects import UtilSnapshot, restore_util, set_util, snapshot_util, util_is_orphaned


class OBJECT_OT_relay_boolean_standard(ModifierModalOperator):
    bl_idname = "object.relay_boolean_standard"
    bl_label = "Boolean"
    bl_description = describe("Combine 2+ objects with an intersect, union, or difference boolean")

    recall_modifier_type = "BOOLEAN"
    RECALL_NOUN = "boolean"
    CREATE_NOUN = "a boolean"

    MESH_ANALYSIS = [MeshAnalysis.WIREFRAMES, MeshAnalysis.FACE_ORIENTATION]

    operation: bpy.props.EnumProperty(
        name="Operation",
        items=(
            ("NONE", "None", "Choose the operation interactively"),
            ("INTERSECT", "Intersect", "Keep the volume shared by the target and each util"),
            ("UNION", "Union", "Add the volume of each util to the target"),
            ("DIFFERENCE", "Difference", "Subtract the volume of each util from the target"),
        ),
        default="NONE",
    )

    MENU_RESET_PROPERTIES = {
        "operation": "NONE",
    }

    overlay_properties = {
        "operation": OptionsList("Operation", {"Difference": "DIFFERENCE", "Union": "UNION", "Intersect": "INTERSECT"}),
        "solver": OptionsList("Solver", boolean_solver_options()),
    }

    MODIFIER_FIELDS = {
        "operation": "operation",
        "solver": "solver",
    }

    OPERATION_DESCRIPTIONS = {
        "INTERSECT": "Keep the volume shared by the target and each util",
        "UNION": "Add the volume of each util to the target",
        "DIFFERENCE": "Subtract the volume of each util from the target",
    }

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        if properties.recall_mode:
            return describe(
                "Recall this boolean modifier",
                ((Key.CTRL, "Delete this boolean modifier"),),
            )

        return cls.OPERATION_DESCRIPTIONS.get(properties.operation, cls.bl_description)

    # The menu has an entry for each operation as well as the interactive
    # entry, and only the interactive entry can recall an existing boolean.
    @classmethod
    def can_be_recalled(cls, modifier: Modifier, properties: dict[str, Any]) -> bool:
        return properties.get("operation") is None

    def _recall_properties(self) -> dict[str, Any]:
        return {"operation": None if self.operation == "NONE" else self.operation}

    def invoke(self, context: Context, event: Event) -> OperatorResult:
        if not self.recall_mode:
            if not ctx_has_at_least_selected(context, 2):
                self.report({"WARNING"}, "Select at least two objects")

                return {"CANCELLED"}

            if self.operation != "NONE":
                return self._apply_quick(context)

        return super().invoke(context, event)

    def _apply_quick(self, context: Context) -> OperatorResult:
        active_object = ctx_active_object(context)
        for util in self._selected_utils(context):
            self._connect_util(active_object, util, self.operation)

        return {"FINISHED"}

    def _selected_utils(self, context: Context) -> list[Object]:
        selected_objects = ctx_selected_objects(context)

        return [obj for obj in selected_objects if obj is not context.active_object]

    def _connect_util(self, target: Object, util: Object, operation: str) -> BooleanModifier:
        modifier = add_boolean_modifier(target, util, operation)
        parent_keeping_transform(util, target)
        set_util(util)

        return modifier

    # Each selected util becomes one boolean on the active object, instead of one modifier on each selected
    # object. Each util is snapshotted first, because connecting it changes its display settings and parenting.
    def _create_modifiers(self, context: Context) -> None:
        target = ctx_active_object(context)
        self.util_snapshots: list[UtilSnapshot] = []

        for util in self._selected_utils(context):
            self.util_snapshots.append(snapshot_util(util))
            self.created_modifiers.append(
                (target, self._connect_util(target, util, self._get_property_value("operation"))))

    # The base class removes the modifiers, but each util still has the display
    # settings and parenting that this run gave it, so each util is restored.
    def _on_cancel(self, context: Context) -> None:
        super()._on_cancel(context)

        if self.recall_mode:
            return

        for snapshot in self.util_snapshots:
            restore_util(snapshot)

    # Removing the boolean leaves its util behind, and a util that nothing else uses is removed as well. The util
    # is read from the modifier first, because the modifier no longer exists after the base class removes it.
    def _on_delete(self, modifier: Modifier) -> None:
        util = cast(BooleanModifier, modifier).object

        super()._on_delete(modifier)

        if util is not None and util_is_orphaned(bpy.context, util):
            remove_object(util)


def register() -> None:
    register_modal_operator(OBJECT_OT_relay_boolean_standard)


def unregister() -> None:
    unregister_modal_operator(OBJECT_OT_relay_boolean_standard)
