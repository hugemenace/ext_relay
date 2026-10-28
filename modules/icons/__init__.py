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


import os
import bpy.utils.previews

from typing import Optional
from bpy.utils.previews import ImagePreviewCollection


# This group holds image files instead of registerable modules, so it manages its preview collection itself.
ORDER = -80

ICONS_DIRECTORY = os.path.dirname(__file__)

_previews: Optional[ImagePreviewCollection] = None


# Blender frees the whole preview collection on unregister, so any earlier icon ID is no longer valid. Every lookup goes
# through this function, which loads the icon from disk again the first time it is asked for after each registration.
def icon_value(name: str) -> int:
    if _previews is None:
        return 0

    if name in _previews:
        return _previews[name].icon_id

    return _previews.load(name, os.path.join(ICONS_DIRECTORY, f"{name}.png"), "IMAGE").icon_id


def reload() -> None:
    pass


def register() -> None:
    global _previews
    _previews = bpy.utils.previews.new()


def unregister() -> None:
    global _previews

    if _previews is not None:
        bpy.utils.previews.remove(_previews)
        _previews = None
