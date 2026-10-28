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
# Relay: A modifier & data-first modeling toolkit
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from typing import Optional
from bpy.types import Object

from ..lib.operators import describe
from ...common.meshes import selected_vertex_indices
from .shared_span_operator import SpanOperator, span_properties
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class MESH_OT_relay_set_vertex_distance(SpanOperator):
    bl_idname = "mesh.relay_set_vertex_distance"
    bl_label = "Set Vertex Distance"
    bl_description = describe("Set the distance between the two selected vertices")

    DEGENERATE_WARNING = "The selected vertices are in the same position"

    overlay_properties = span_properties("Distance")

    def _resolve_pairs(self, obj: Object) -> Optional[list[tuple[int, int]]]:
        indices = selected_vertex_indices(obj)

        if len(indices) != 2:
            self.report({"WARNING"}, "Select exactly two vertices")

            return None

        start, end = sorted(indices)

        return [(start, end)]


def register() -> None:
    register_modal_operator(MESH_OT_relay_set_vertex_distance)


def unregister() -> None:
    unregister_modal_operator(MESH_OT_relay_set_vertex_distance)
