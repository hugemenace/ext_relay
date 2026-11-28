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


from .property_toggle import Toggle
from ..config import modal as modal_config
from ..config import analysis as analysis_config
from ...common.viewports import set_overlay_state
from .base_modal_operator_protocol import MixinBase
from ..lib.mesh_analysis import analysis_description, mesh_analysis_state, set_mesh_analysis


MESH_ANALYSIS_PROPERTY = "mesh_analysis"


# Wireframes and face orientation are viewport overlay settings, so the
# overlays named in `MESH_ANALYSIS` are snapshotted and restored afterwards.
class MeshAnalysisMixin(MixinBase):
    # The toggle is added at the end of the property list because it changes the viewport,
    # not the geometry. Its shortcut letter is fixed, so it is the same in every operator.
    def _add_mesh_analysis_property(self) -> None:
        self.properties_state[MESH_ANALYSIS_PROPERTY] = Toggle(
            analysis_config.PROPERTY_LABEL, False,
            description=analysis_description(self.MESH_ANALYSIS),
            shortcut=modal_config.MESH_ANALYSIS_SHORTCUT,
        )

    def _init_mesh_analysis(self) -> None:
        self.mesh_analysis_state = mesh_analysis_state(self.draw_area, self.MESH_ANALYSIS)

        self._refresh_mesh_analysis()

    def _refresh_mesh_analysis(self) -> None:
        shown = self._get_property_value(MESH_ANALYSIS_PROPERTY)

        set_mesh_analysis(self.draw_area, self.MESH_ANALYSIS, shown)

    # Teardown calls this even if the operator has no mesh analysis, so there may be no
    # snapshot to restore. The snapshot is cleared first, so a second call does nothing.
    def _restore_mesh_analysis(self) -> None:
        state = getattr(self, "mesh_analysis_state", None)

        if state is not None:
            self.mesh_analysis_state = None
            set_overlay_state(self.draw_area, state)
