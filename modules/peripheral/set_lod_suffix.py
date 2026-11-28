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


import re
import bpy

from typing import Any
from bpy.types import Context

from ...common.shortcuts import describe
from ..core.base_operator import BaseOperator
from ...common.operators import OperatorResult
from ...common.polling import SELECTED_OBJECTS, ctx_selected_objects, poll_with_message


TRAILING_LOD = re.compile(r"_(?:high|low)$")

TRAILING_COUNTERS = (
    re.compile(r"(.+?)(?:\.[0-9]+)+$"),
    re.compile(r"(.+?)(?:_[0-9]+)+$"),
)


class OBJECT_OT_relay_set_lod_suffix(BaseOperator):
    bl_idname = "object.relay_set_lod_suffix"
    bl_label = "Set LOD Suffix"
    bl_description = describe("Suffix every selected object with the chosen level of detail")

    lod: bpy.props.EnumProperty(
        name="Level of Detail",
        items=(
            ("HIGH", "High", "Suffix the selected object names with _high"),
            ("LOW", "Low", "Suffix the selected object names with _low"),
        ),
        default="HIGH",
        options={"HIDDEN"}
    )

    LOD_DESCRIPTIONS = {
        "HIGH": "Suffix every selected object with _high, marking it as the high poly bake source",
        "LOW": "Suffix every selected object with _low, marking it as the low poly bake target",
    }

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SELECTED_OBJECTS)

    @classmethod
    def description(cls, context: Context, properties: Any) -> str:
        return cls.LOD_DESCRIPTIONS.get(properties.lod, cls.bl_description)

    def execute(self, context: Context) -> OperatorResult:
        objects = ctx_selected_objects(context)

        if not objects:
            return {"CANCELLED"}

        for obj in objects:
            obj.name = self._suffixed_name(obj.name)

            if obj.data is not None:
                obj.data.name = obj.name

        self.report({"INFO"}, f"Suffixed {len(objects)} object(s) with {self._suffix()}")

        return {"FINISHED"}

    def _suffix(self) -> str:
        return f"_{self.lod.lower()}"

    def _suffixed_name(self, name: str) -> str:
        # Trailing counters such as Blender's `.001` and ZenSet's `_1` come after any LOD suffix
        # already on the name, so they are removed first. The LOD suffix is then replaced.
        for counter in TRAILING_COUNTERS:
            name = counter.sub(r"\1", name)

        return TRAILING_LOD.sub("", name) + self._suffix()


def register() -> None:
    bpy.utils.register_class(OBJECT_OT_relay_set_lod_suffix)


def unregister() -> None:
    bpy.utils.unregister_class(OBJECT_OT_relay_set_lod_suffix)
