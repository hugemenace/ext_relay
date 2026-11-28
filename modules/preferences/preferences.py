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

from typing import Any
from bpy.types import Context
from bpy.props import FloatProperty, FloatVectorProperty

from ... import HOST
from .tabs import TABS
from ...common import ui
from ...common.host import package
from ...common import predict_preferences
from ..config import modal as modal_config
from ..config import theme as theme_config
from ..config import overlay as overlay_config
from ...common.preference_store import PreferenceStore
from ...common.usage_stats import UsageStatsPreferences
from ...common.preferences import limit_property, toggle_property


class RelayPreferences(UsageStatsPreferences, bpy.types.AddonPreferences):
    bl_idname = package()

    tab: ui.tab_property(TABS)
    enable_predictions: toggle_property(predict_preferences.ENABLED)
    enable_auto_prediction_threshold: toggle_property(predict_preferences.AUTOMATIC_SKIPPING)
    auto_prediction_max_time: limit_property(predict_preferences.MAX_TIME)

    def draw(self, context: Context) -> None:
        ui.draw_preferences(self, HOST, TABS)


STORE = PreferenceStore(RelayPreferences)


def theme_color_properties() -> dict[str, Any]:
    return {
        color.attribute: FloatVectorProperty(
            name=color.label,
            description=color.description,
            subtype="COLOR",
            size=3,
            min=0.0,
            max=1.0,
            default=color.default
        )
        for color in theme_config.COLORS
    }


def overlay_setting_properties() -> dict[str, Any]:
    return {
        setting.attribute: FloatProperty(
            name=setting.label,
            description=setting.description,
            subtype=setting.subtype,
            min=setting.minimum,
            max=setting.maximum,
            default=setting.default
        )
        for setting in overlay_config.SETTINGS
    }


def modal_setting_properties() -> dict[str, Any]:
    return {
        setting.attribute: FloatProperty(
            name=setting.label,
            description=setting.description,
            subtype=setting.subtype,
            precision=setting.precision,
            min=setting.minimum,
            max=setting.maximum,
            default=setting.default
        )
        for setting in modal_config.SETTINGS
    }


# Blender only registers the properties in a class's annotations. The theme, overlay and modal properties are
# built from their config tables, so they are added to the annotations before the store registers the class.
def register() -> None:
    annotations = dict(getattr(RelayPreferences, "__annotations__", {}))
    annotations.update(theme_color_properties())
    annotations.update(overlay_setting_properties())
    annotations.update(modal_setting_properties())
    RelayPreferences.__annotations__ = annotations

    STORE.register()


def unregister() -> None:
    STORE.unregister()
