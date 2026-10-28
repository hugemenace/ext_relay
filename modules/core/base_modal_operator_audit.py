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
from bpy.types import Context, Object

from ..lib.audits import audit_objects
from .base_modal_operator_protocol import MixinBase
from ...common.polling import ctx_is_object_mode, ctx_selected_objects


# An unapplied transform or overlapping vertices can spoil a modifier's result without any warning. A
# subclass names the checks it needs in `MESH_AUDITS`, and they run again whenever the properties change.
class MeshAuditMixin(MixinBase):
    def _run_mesh_audit(self, context: Context) -> None:
        self.mesh_audit_targets = self._audit_targets(context)
        self.mesh_audit_live = True

        self._refresh_mesh_audit(context)

    # If a check exceeds its limits, the live audit stops for the rest of the run, to avoid that delay on
    # every event. The last result stays on screen, and the overlay says that the live check is disabled.
    def _refresh_mesh_audit(self, context: Context) -> None:
        if not self.mesh_audit_live:
            return

        audit = audit_objects(
            context.evaluated_depsgraph_get(), self.mesh_audit_targets, self.MESH_AUDITS)

        self.mesh_audit_issues = audit.issues
        self.mesh_audit_live = audit.live

    # In edit mode, the mesh data is not updated from the edit-mode `bmesh`, so a vertex check would read old
    # positions. Every operator that uses audits runs in object mode, so nothing is audited in edit mode.
    def _audit_targets(self, context: Context) -> list[Object]:
        if not ctx_is_object_mode(context):
            return []

        return [obj for obj in ctx_selected_objects(context) if obj.type == "MESH"]

    def _mesh_audit_warnings(self) -> Optional[list[str]]:
        return getattr(self, "mesh_audit_issues", None)
