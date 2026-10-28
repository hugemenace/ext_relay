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
from .shared_span_operator import SpanOperator, span_properties
from ...common.meshes import elements_share_vertices, selected_edge_vertex_pairs
from ..core.base_modal_operator import register_modal_operator, unregister_modal_operator


class MESH_OT_relay_set_edge_length(SpanOperator):
    bl_idname = "mesh.relay_set_edge_length"
    bl_label = "Set Edge Length"
    bl_description = describe("Set the length of each of the selected edges")

    DEGENERATE_WARNING = "One of the selected edges has no length"

    overlay_properties = span_properties("Length")

    def _resolve_pairs(self, obj: Object) -> Optional[list[tuple[int, int]]]:
        pairs = selected_edge_vertex_pairs(obj)

        if not pairs:
            self.report({"WARNING"}, "Select at least one edge")

            return None

        # Edges that share a vertex would each move it to a different
        # position, so the selection is rejected instead of choosing one.
        if elements_share_vertices(pairs):
            self.report({"WARNING"}, "The selected edges must not share any vertices")

            return None

        return pairs


def register() -> None:
    register_modal_operator(MESH_OT_relay_set_edge_length)


def unregister() -> None:
    unregister_modal_operator(MESH_OT_relay_set_edge_length)
