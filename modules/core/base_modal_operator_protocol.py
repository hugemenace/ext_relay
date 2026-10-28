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


from mathutils import Vector
from typing import TYPE_CHECKING, Any, Dict, Optional, Protocol, Union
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
    recall_modifier: Optional[Modifier]
    recall_modifier_type: Optional[str]

    SUPPORTS_RECALL: bool
    STAGES: Dict[str, str]
    MESH_AUDITS: list[MeshAudit]
    MESH_ANALYSIS: list[MeshAnalysis]
    MODIFIER_KIND: "ModifierKind"
    MODIFIER_FIELDS: Dict[str, str]
    DEFAULT_ACTIVE_PROPERTY: Optional[Union[str, list[str], tuple[str, ...]]]

    active_stage: Optional[str]
    typed_inputs: Dict[str, TypedInput]
    active_property_key: Optional[str]
    properties_state: Dict[str, Property]
    previous_values: Dict[str, Any]
    previously_visible_keys: set[str]

    fine_step_enabled: bool
    mouse_drag_active: bool
    mouse_step_accumulator: float

    navigation_active: bool
    navigation_region: Region
    navigation_region_3d: RegionView3D

    pick_object: Object
    pick_mesh: Optional[PickMesh]
    hover: Optional[tuple[str, Any]]
    element_radii: Dict[tuple[str, Any], float]
    element_centers: Dict[tuple[str, Any], Vector]

    draw_window: Window
    draw_area: Area
    draw_scale: float
    draw_handler: Any
    viewport_draw_handler: Any
    mesh_analysis_state: Optional[dict[str, bool]]
    mesh_audit_live: bool
    mesh_audit_targets: list[Object]
    mesh_audit_issues: Optional[list[str]]

    def _changed(self, context: Context) -> OperatorResult: ...
    def _on_action(self, context: Context, key: str) -> None: ...
    def _settle_visibility(self) -> None: ...
    def _recall_status_name(self) -> Optional[str]: ...
    def _mesh_audit_warnings(self) -> Optional[list[str]]: ...
    def _redraw(self, context: Optional[Context] = None) -> OperatorResult: ...
    def _get_property_value(self, key: str) -> Any: ...
    def set_resolved_value(self, key: str, value: Any) -> None: ...
    def _visible_property_keys(self) -> list[str]: ...
    def _shortcut_bindings(self) -> dict[str, str]: ...
    def _mouse_adjusting_active_property(self) -> bool: ...
    def _discard_typed_input(self, key: str) -> None: ...

    @classmethod
    def can_be_recalled(cls, modifier: Modifier, properties: dict[str, Any]) -> bool: ...

    def report(self, type: Optional[set["WmReportItems"]], message: str) -> None: ...
    def _delete_recalled_modifier(self, context: Context) -> OperatorResult: ...
    def _resolve_recalled_modifier(self, obj: Object) -> Optional[Modifier]: ...


# Every mixin inherits this, so the type checker knows every shared member while it checks one
# mixin. At runtime it is a plain `object`, to keep the protocol out of the operator's MRO.
if TYPE_CHECKING:
    MixinBase = ModalOperatorSurface
else:
    MixinBase = object
