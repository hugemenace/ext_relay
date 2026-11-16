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


import bpy

from typing import Any
from bpy.types import Context
from bpy.props import BoolProperty, IntProperty, FloatProperty, FloatVectorProperty

from ... import HOST
from .tabs import TABS
from ...common import ui
from ...common.host import package
from ..config import modal as modal_config
from ..config import theme as theme_config
from ..config import overlay as overlay_config
from ..config import predictions as prediction_config
from ...common.preference_store import PreferenceStore
from ...common.usage_stats import UsageStatsPreferences


class RelayPreferences(UsageStatsPreferences, bpy.types.AddonPreferences):
    bl_idname = package()

    tab: ui.tab_property(TABS)
    enable_predictions: BoolProperty(
        name=prediction_config.ENABLED.label,
        description=prediction_config.ENABLED.description,
        default=prediction_config.ENABLED.default,
    )
    enable_auto_prediction_threshold: BoolProperty(
        name=prediction_config.AUTOMATIC_SKIPPING.label,
        description=prediction_config.AUTOMATIC_SKIPPING.description,
        default=prediction_config.AUTOMATIC_SKIPPING.default,
    )
    auto_prediction_max_time: IntProperty(
        name=prediction_config.MAX_TIME.label,
        description=prediction_config.MAX_TIME.description,
        default=prediction_config.MAX_TIME.default,
        min=prediction_config.MAX_TIME.minimum,
        soft_max=prediction_config.MAX_TIME.soft_maximum,
    )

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
