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


from mathutils import Vector
from bpy.types import Context, Object

from ..core.property import Property
from ..core.property_numeric import Numeric
from ..core.property_options_list import OptionsList
from ...common.meshes import write_vertex_coordinates
from ..core.base_modal_operator import BaseModalOperator
from ...common.polling import SINGLE_EDIT_MESH, poll_with_message


def distance_properties(label: str) -> dict[str, Property]:
    return {
        "distance_type": OptionsList("Type", {"Offset": "OFFSET", "Absolute": "ABSOLUTE"}),
        "distance_offset": Numeric(
            label, 0.0,
            step=0.1, fine_step=0.01, unit="LENGTH",
            visible_when=lambda values: values["distance_type"] == "OFFSET",
        ),
        "distance_absolute": Numeric(
            label, 0.0,
            step=0.1, fine_step=0.01, min=0.0, unit="LENGTH",
            visible_when=lambda values: values["distance_type"] == "ABSOLUTE",
        ),
    }


class AdjustOperator(BaseModalOperator):
    VIEWPORT_DRAWING = True

    DEFAULT_ACTIVE_PROPERTY = ("distance_offset", "distance_absolute")

    obj: Object
    original_coordinates: dict[int, Vector]

    @classmethod
    def poll(cls, context: Context) -> bool:
        return poll_with_message(cls, context, *SINGLE_EDIT_MESH)

    # An offset is the change in distance, and an absolute value is the final distance. Both are
    # converted to a change in distance, so the geometry code only handles one kind of value.
    def _resolved_delta(self, reference: float) -> float:
        if self._get_property_value("distance_type") == "OFFSET":
            return self._get_property_value("distance_offset")

        return self._get_property_value("distance_absolute") - reference

    def _resolved_length(self, reference: float) -> float:
        return reference + self._resolved_delta(reference)

    def _on_cancel(self, context: Context) -> None:
        write_vertex_coordinates(self.obj, self.original_coordinates)
