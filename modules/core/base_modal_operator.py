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
import traceback

from bpy.types import Context, Event
from typing import TYPE_CHECKING, Any

from ... import HOST
from ..config.modal import ModifierKey
from ..config import modal as modal_config
from ...common.errors import reports_errors
from ...common.drawing import viewport_scale
from ...common.polling import ctx_is_view_3d
from ...common.operators import OperatorResult
from .base_modal_operator_stages import StagesMixin
from .base_modal_operator_recall import RecallMixin
from .base_modal_operator_overlay import OverlayMixin
from .base_modal_operator_picking import PickingMixin
from .base_modal_operator_audit import MeshAuditMixin
from .base_modal_operator_viewport import ViewportMixin
from .base_modal_operator_navigation import NavigationMixin
from .base_modal_operator_analysis import MeshAnalysisMixin
from .base_modal_operator_typed_input import TypedInputMixin
from .base_modal_operator_properties import PropertyStateMixin
from .base_modal_operator_protocol import ModalOperatorSurface
from .base_modal_operator_helpers import active_modifiers, event_matches
from .base_modal_operator_modifier import ModifierFieldsMixin, ModifierKind


class BaseModalOperator(
    PropertyStateMixin, StagesMixin, TypedInputMixin, NavigationMixin, OverlayMixin,
    ViewportMixin, MeshAnalysisMixin, MeshAuditMixin, PickingMixin, ModifierFieldsMixin,
    RecallMixin, bpy.types.Operator
):
    bl_options = {"REGISTER", "UNDO", "BLOCKING", "GRAB_CURSOR"}

    overlay_properties = {}
    recall_modifier = None
    recall_object = None

    STAGES = {}
    MODIFIER_FIELDS = {}
    MODIFIER_KIND = ModifierKind.NATIVE
    DEFAULT_ACTIVE_PROPERTY = None
    CURSOR_PICKING = False
    VIEWPORT_DRAWING = False
    MESH_ANALYSIS = []
    MESH_AUDITS = []
    SUPPORTS_RECALL = False

    SHARED_PROPERTIES: dict[str, Any] = {
        "recall_mode": bpy.props.BoolProperty(name="Recall Mode", default=False),
        "modifier_name": bpy.props.StringProperty(name="Modifier Name", default=""),
        "attribute_name": bpy.props.StringProperty(name="Attribute Name", default=""),
        "vertex_group_name": bpy.props.StringProperty(name="Vertex Group Name", default=""),
    }

    MENU_RESET_PROPERTIES = {}

    @reports_errors(HOST)
    def invoke(self, context: Context, event: Event) -> OperatorResult:
        # The overlay and navigation need a 3D viewport. A failed poll would ignore a key binding
        # outside the viewport without any message, so `invoke` reports a warning instead.
        if not ctx_is_view_3d(context):
            self.report({"WARNING"}, "Only available in the 3D viewport")

            return {"CANCELLED"}

        if self.recall_mode:
            result = self._recall_invoke_guard(context, event)

            if result is not None:
                return result

        self.properties_state = {key: prop.copy() for key, prop in self.overlay_properties.items()}

        if self.MESH_ANALYSIS:
            self._add_mesh_analysis_property()

        self._init_stages()
        self.active_property_key = self._initial_active_property_key()
        self.fine_step_enabled = False
        self.typed_inputs = {}
        self.mouse_drag_active = False
        self.mouse_previous_x = event.mouse_x
        self.mouse_step_accumulator = 0.0
        assert context.window is not None and context.area is not None
        self.draw_window = context.window
        self.draw_area = context.area
        self.draw_scale = viewport_scale(context)
        self._init_navigation(context, event)

        if self.MESH_ANALYSIS:
            self._init_mesh_analysis()

        # A native modifier's field names are fixed, so they are resolved here. A Geometry
        # Nodes modifier's field names come from its node group, which does not exist yet,
        # so those operators resolve them in `_on_invoke` after creating the group.
        if self.MODIFIER_KIND == ModifierKind.NATIVE:
            self._resolve_modifier_fields(None)

        # `_on_invoke` and the first property change run subclass code that can raise, and the draw
        # handler may already be added by then. If anything fails, everything is torn down so that the
        # overlay is not left on screen, and the error is raised again for `reports_errors` to report.
        try:
            self._on_invoke(context)
            self._retarget_active_property()
            self.previously_visible_keys = set(self._visible_property_keys())
            self.draw_handler = bpy.types.SpaceView3D.draw_handler_add(self._draw_overlay, (), "WINDOW", "POST_PIXEL")

            if self.VIEWPORT_DRAWING:
                self._add_viewport_drawing()

            self._on_property_change(context, set())
            self.previous_values = self._resolved_values()

            # The audit reads the evaluated mesh, so it runs after the first property change has written the modifier.
            if self.MESH_AUDITS:
                self._run_mesh_audit(context)
        except Exception:
            self._abort(context)

            raise

        self._tag_redraw_viewports(context)
        window_manager = context.window_manager
        assert window_manager is not None
        window_manager.modal_handler_add(self)

        return {"RUNNING_MODAL"}

    # If handling an event raises, `_abort` runs before the error is
    # reported, so the overlay and its draw handler are always removed.
    @reports_errors(HOST, clean_up=lambda operator, context: operator._abort(context))
    def modal(self, context: Context, event: Event) -> OperatorResult:
        return self._handle_event(context, event)

    # The handlers run in this order, and the order matters. Navigation takes an event before
    # anything else, a finish or cancel key comes before anything that edits a value, and typed input
    # takes priority over stepping. A handler returns `None` to pass the event on to the next one.
    EVENT_HANDLERS = (
        "_handle_navigation_events",
        "_sync_modifier_keys",
        "_handle_lifecycle_events",
        "_handle_focus_events",
        "_handle_value_events",
    )

    def _handle_event(self, context: Context, event: Event) -> OperatorResult:
        for name in self.EVENT_HANDLERS:
            result = getattr(self, name)(context, event)

            if result is not None:
                return result

        return {"RUNNING_MODAL"}

    # While navigation is on, every event moves the view instead of changing the properties, so
    # the fine step and mouse drag states are reset instead of following Shift and Ctrl. Escape
    # is passed on, so that it still cancels the operator without leaving navigation first.
    def _handle_navigation_events(self, context: Context, event: Event) -> OperatorResult | None:
        if self._handle_navigation_toggle(event):
            self.mouse_drag_active = False
            self.fine_step_enabled = False

            return self._redraw(context)

        if self.navigation_active and event_matches(event, modal_config.NAVIGATION_CANCEL_KEYS):
            return None

        if self.navigation_active:
            self._handle_navigation(event)
            self.mouse_drag_active = False
            self.fine_step_enabled = False

            return self._redraw(context)

        return None

    # Shift and Ctrl are held down instead of pressed, so their state is read from every
    # event instead of being matched as a key binding. This never consumes the event.
    def _sync_modifier_keys(self, context: Context, event: Event) -> OperatorResult | None:
        if event.shift != self.fine_step_enabled:
            self.fine_step_enabled = event.shift
            self._tag_redraw_viewports(context)

        if event.ctrl != self.mouse_drag_active:
            self.mouse_drag_active = event.ctrl
            self.mouse_previous_x = event.mouse_x
            self.mouse_step_accumulator = 0.0
            self._tag_redraw_viewports(context)

        return None

    def _handle_lifecycle_events(self, context: Context, event: Event) -> OperatorResult | None:
        finish_keys = modal_config.FINISH_KEYS_REDUCED if self.CURSOR_PICKING else modal_config.FINISH_KEYS

        if event_matches(event, finish_keys):
            return self._finish(context)

        if self.CURSOR_PICKING and event_matches(event, modal_config.PICK_KEYS):
            self._on_pick(context, event)

            return self._changed(context)

        if self.CURSOR_PICKING and event_matches(event, modal_config.PICK_ALTERNATE_KEYS):
            self._on_alternate_pick(context, event)

            return self._changed(context)

        if event_matches(event, modal_config.RETRACT_KEYS) and self._on_retract(context):
            return self._changed(context)

        if event_matches(event, modal_config.CANCEL_KEYS):
            self.cancel(context)

            return {"CANCELLED"}

        if event_matches(event, modal_config.UNDO_KEYS):
            self._on_undo(context)

            return self._changed(context)

        return None

    # This runs before typed input handles the event, so that focus keys still work while a
    # value is being typed, and a digit still reaches its property. Once a value is being
    # typed, letters go into it to name a unit, so shortcuts only run between values.
    def _handle_focus_events(self, context: Context, event: Event) -> OperatorResult | None:
        if event_matches(event, modal_config.CYCLE_NEXT_KEYS):
            self._cycle_active_property(1)

            return self._redraw(context)

        if event_matches(event, modal_config.CYCLE_PREVIOUS_KEYS):
            self._cycle_active_property(-1)

            return self._redraw(context)

        typed_key = event.value == "PRESS" and event.type in modal_config.TYPED_INPUT_KEYS

        if typed_key and self._active_property_supports_typed_input():
            self._append_typed_input(modal_config.TYPED_INPUT_KEYS[event.type])

            return self._changed(context)

        unit_character = self._typed_unit_character(event)

        if unit_character is not None:
            self._append_typed_input(unit_character)

            return self._changed(context)

        if event.value == "PRESS" and active_modifiers(event) == ModifierKey.NONE:
            key = self._shortcut_bindings().get(event.type)

            if key is not None:
                self._trigger_shortcut(context, key)

                return self._changed(context)

        return None

    # While a value is being typed, only typing edits it, so stepping and dragging are ignored.
    def _handle_value_events(self, context: Context, event: Event) -> OperatorResult | None:
        if self._typed_input_active():
            return self._handle_typed_input_edit(context, event)

        if self.mouse_drag_active and event.type == "MOUSEMOVE":
            self._adjust_active_property_by_mouse(event.mouse_x - self.mouse_previous_x, event.shift)
            self.mouse_previous_x = event.mouse_x

            return self._changed(context)

        if self.CURSOR_PICKING and event.type == "MOUSEMOVE":
            if self._on_mouse_move(context, event):
                return self._redraw(context)

            return {"RUNNING_MODAL"}

        if event_matches(event, modal_config.STEP_UP_KEYS):
            self._adjust_active_property(1, False)

            return self._changed(context)

        if event_matches(event, modal_config.FINE_STEP_UP_KEYS):
            self._adjust_active_property(1, True)

            return self._changed(context)

        if event_matches(event, modal_config.STEP_DOWN_KEYS):
            self._adjust_active_property(-1, False)

            return self._changed(context)

        if event_matches(event, modal_config.FINE_STEP_DOWN_KEYS):
            self._adjust_active_property(-1, True)

            return self._changed(context)

        if event_matches(event, modal_config.RESET_KEYS):
            self._reset_active_property()

            return self._changed(context)

        return None

    def _redraw(self, context: Context | None = None) -> OperatorResult:
        self._tag_redraw_viewports(context)

        return {"RUNNING_MODAL"}

    # Visibility is settled before the changes are found, so a property that settling
    # resets counts as a change. The values are recorded again after `_on_property_change`,
    # so any values the hook writes are not reported as changes on the next event.
    def _changed(self, context: Context) -> OperatorResult:
        self._settle_visibility()
        self._on_property_change(context, self._changed_property_keys())
        self.previous_values = self._resolved_values()

        if self.MESH_ANALYSIS:
            self._refresh_mesh_analysis()

        if self.MESH_AUDITS:
            self._refresh_mesh_audit(context)

        return self._redraw(context)

    def _on_invoke(self, context: Context) -> None:
        pass

    def _on_pick(self, context: Context, event: Event) -> None:
        pass

    def _on_alternate_pick(self, context: Context, event: Event) -> None:
        pass

    def _on_retract(self, context: Context) -> bool:
        return False

    def _on_undo(self, context: Context) -> None:
        pass

    def _on_mouse_move(self, context: Context, event: Event) -> bool:
        return False

    def _on_action(self, context: Context, key: str) -> None:
        pass

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        pass

    def _on_cancel(self, context: Context) -> None:
        pass

    def _on_finish(self, context: Context) -> None:
        pass

    def _finish(self, context: Context) -> OperatorResult:
        self._on_finish(context)
        self._teardown(context)

        return {"FINISHED"}

    def cancel(self, context: Context) -> None:
        self._on_cancel(context)
        self._teardown(context)

    # Every exit path calls this to remove the operator's drawing and pick mesh, and to restore the viewport overlays.
    def _teardown(self, context: Context) -> None:
        self._teardown_picking()
        self._restore_mesh_analysis()
        self._remove_viewport_drawing()
        self._remove_overlay(context)

    # This is used on error paths, where `_on_cancel` may be the code that
    # failed, so an error in `_on_cancel` is printed and the teardown still runs.
    def _abort(self, context: Context) -> None:
        try:
            self._on_cancel(context)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

        self._teardown(context)


# Each mixin is typed against `ModalOperatorSurface`, so this checks that the full operator still
# matches that protocol. Type checking fails if a member's signature no longer matches the protocol.
if TYPE_CHECKING:
    def _assert_modal_operator_surface(  # pyright: ignore[reportUnusedFunction]
        operator: BaseModalOperator,
    ) -> ModalOperatorSurface:
        return operator


# Blender only registers the properties in a class's own `__annotations__`, and a
# subclass does not inherit its base class's annotations. The shared modal properties
# are therefore added to each operator's annotations before it is registered.
def register_modal_operator(operator: type[bpy.types.Operator]) -> None:
    annotations = dict(getattr(operator, "__annotations__", {}))
    annotations.update(BaseModalOperator.SHARED_PROPERTIES)
    operator.__annotations__ = annotations
    bpy.utils.register_class(operator)


def unregister_modal_operator(operator: type[bpy.types.Operator]) -> None:
    bpy.utils.unregister_class(operator)
