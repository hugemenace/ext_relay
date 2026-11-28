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
from typing import TYPE_CHECKING, Any, Protocol
from bpy.types import Area, Context, Modifier, Object, Region, RegionView3D, Window

from .property import Property
from ..lib.audits import MeshAudit
from .typed_input import TypedInput
from ...common.picking import PickMesh
from ..lib.mesh_analysis import MeshAnalysis
from ...common.operators import OperatorResult

if TYPE_CHECKING:
    from bpy.stub_internal.rna_enums import WmReportItems

    from .base_modal_operator_modifier import ModifierKind


# The mixins that make up `BaseModalOperator` use members that the other
# mixins define, so this protocol declares every member that they share.
class ModalOperatorSurface(Protocol):
    bl_idname: str
    bl_label: str

    recall_mode: bool
    modifier_name: str
    attribute_name: str
    vertex_group_name: str
    recall_modifier: Modifier | None
    recall_modifier_type: str | None

    SUPPORTS_RECALL: bool
    STAGES: dict[str, str]
    MESH_AUDITS: list[MeshAudit]
    MESH_ANALYSIS: list[MeshAnalysis]
    MODIFIER_KIND: "ModifierKind"
    MODIFIER_FIELDS: dict[str, str]
    DEFAULT_ACTIVE_PROPERTY: str | list[str] | tuple[str, ...] | None

    active_stage: str | None
    typed_inputs: dict[str, TypedInput]
    active_property_key: str | None
    properties_state: dict[str, Property]
    previous_values: dict[str, Any]
    previously_visible_keys: set[str]

    fine_step_enabled: bool
    mouse_drag_active: bool
    mouse_step_accumulator: float

    navigation_active: bool
    navigation_region: Region
    navigation_region_3d: RegionView3D

    pick_object: Object
    pick_mesh: PickMesh | None
    hover: tuple[str, Any] | None
    element_radii: dict[tuple[str, Any], float]
    element_centers: dict[tuple[str, Any], Vector]

    draw_window: Window
    draw_area: Area
    draw_scale: float
    draw_handler: Any
    viewport_draw_handler: Any
    mesh_analysis_state: dict[str, bool] | None
    mesh_audit_live: bool
    mesh_audit_targets: list[Object]
    mesh_audit_issues: list[str] | None

    def _changed(self, context: Context) -> OperatorResult: ...
    def _on_action(self, context: Context, key: str) -> None: ...
    def _settle_visibility(self) -> None: ...
    def _recall_status_name(self) -> str | None: ...
    def _mesh_audit_warnings(self) -> list[str] | None: ...
    def _redraw(self, context: Context | None = None) -> OperatorResult: ...
    def _get_property_value(self, key: str) -> Any: ...
    def set_resolved_value(self, key: str, value: Any) -> None: ...
    def _visible_property_keys(self) -> list[str]: ...
    def _shortcut_bindings(self) -> dict[str, str]: ...
    def _mouse_adjusting_active_property(self) -> bool: ...
    def _discard_typed_input(self, key: str) -> None: ...

    @classmethod
    def can_be_recalled(cls, modifier: Modifier, properties: dict[str, Any]) -> bool: ...

    def report(self, type: set["WmReportItems"] | None, message: str) -> None: ...
    def _delete_recalled_modifier(self, context: Context) -> OperatorResult: ...
    def _resolve_recalled_modifier(self, obj: Object) -> Modifier | None: ...


# Every mixin inherits this, so the type checker sees every shared member while it checks one
# mixin. At runtime it is a plain `object`, to keep the protocol out of the operator's MRO.
if TYPE_CHECKING:
    MixinBase = ModalOperatorSurface
else:
    MixinBase = object
