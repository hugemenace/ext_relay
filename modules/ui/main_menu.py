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

from bpy.types import Context, UILayout

from ... import HOST
from ...common import predict_cache
from ...common.ui import menu_title
from ..predict import operator_table
from ...common.predict_tables import OperatorEntry
from ...common.predict_menus import PredictMenuBase
from ..predict.predictor_names import NamePredictor
from ..predict.predictor_shape import ShapePredictor
from ..predict.predictor_object import ObjectPredictor
from ...common.predict_engine import PredictionSettings
from ..preferences.predictions import prediction_settings
from ..predict.predictor_edit_mesh import EditMeshPredictor
from ..predict.predictor_modifiers import ModifierPredictor
from ..predict.predictor_edit_object import EditObjectPredictor
from ..predict.predictor_bevel_limits import BevelLimitPredictor
from ..predict.predictor_intersection import IntersectionPredictor
from .shared import SEPARATOR, Submenu, by_mode, draw_items, draw_operator, in_select_mode


ITEMS = by_mode(
    object_mode=(
        Submenu("RELAY_MT_primitive", "Primitive", "MESH_CUBE"),
        Submenu("RELAY_MT_sketch", "Sketch", "OUTLINER_DATA_GREASEPENCIL"),
        SEPARATOR,
        Submenu("RELAY_MT_boolean", "Boolean", "MOD_BOOLEAN"),
        Submenu("RELAY_MT_bevel", "Bevel", "MOD_BEVEL"),
        Submenu("RELAY_MT_extrude", "Extrude", "MOD_SOLIDIFY"),
        Submenu("RELAY_MT_replicate", "Replicate", "MOD_ARRAY"),
        Submenu("RELAY_MT_deform", "Deform", "MOD_SIMPLEDEFORM"),
        Submenu("RELAY_MT_simplify", "Simplify", "MOD_REMESH"),
        Submenu("RELAY_MT_shade", "Shade", "MOD_SMOOTH"),
        SEPARATOR,
        Submenu("RELAY_MT_peripheral", "Peripheral", "EXTERNAL_DRIVE"),
        Submenu("RELAY_MT_scene", "Scene", "SCENE_DATA"),
    ),
    edit_mesh=(
        in_select_mode("verts", "set_vertex_distance"),
        in_select_mode("edges", "set_edge_length"),
        in_select_mode("edges", "mark_sharp_and_seam"),
        in_select_mode("faces", "set_quad_size"),
        "set_origin",
        in_select_mode("faces", Submenu("RELAY_MT_id_material", "Assign ID Material", "MATERIAL")),
        SEPARATOR,
        in_select_mode("verts", "create_vertex_group"),
        "create_mesh_attribute",
    ),
)


def draw_tools(layout: UILayout, context: Context) -> None:
    draw_items(layout, context, ITEMS)


class RELAY_MT_tools(bpy.types.Menu):
    bl_idname = "RELAY_MT_tools"
    bl_label = menu_title(HOST, "Tools")

    def draw(self, context: Context) -> None:
        assert self.layout is not None
        draw_tools(self.layout, context)


class RELAY_MT_main(PredictMenuBase):
    bl_idname = "RELAY_MT_main"
    bl_label = menu_title(HOST, "Create")

    groups = [operator_table.OPERATORS]

    mode_config = {
        "OBJECT": {
            "predictors": [
                ObjectPredictor(), ShapePredictor(), IntersectionPredictor(), ModifierPredictor(),
                BevelLimitPredictor(), NamePredictor(),
            ],
            "submenus": [{"idname": RELAY_MT_tools.bl_idname, "label": "Object Tools...", "draw": draw_tools}],
        },
        "EDIT_MESH": {
            "predictors": [EditMeshPredictor(), EditObjectPredictor()],
            "submenus": [{"idname": RELAY_MT_tools.bl_idname, "label": "Mesh Tools...", "draw": draw_tools}],
        },
    }

    @classmethod
    def _settings(cls) -> PredictionSettings:
        return prediction_settings()

    # A prediction is drawn from its row, as the tools submenu draws it. Otherwise, the recall
    # properties left by an earlier Ctrl-click would not be reset, and a custom icon would be lost.
    def _draw_prediction(self, layout: UILayout, prediction: OperatorEntry) -> None:
        draw_operator(layout, operator_table.prediction_row(prediction))


def register() -> None:
    bpy.utils.register_class(RELAY_MT_tools)
    bpy.utils.register_class(RELAY_MT_main)
    predict_cache.register()


def unregister() -> None:
    predict_cache.unregister()
    bpy.utils.unregister_class(RELAY_MT_main)
    bpy.utils.unregister_class(RELAY_MT_tools)
