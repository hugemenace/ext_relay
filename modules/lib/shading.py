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


from bpy.types import Object, Modifier, NodesModifier

from ...common.modifiers import has_modifier
from ..config import node_groups as node_groups_config


# Relay's own modifier is found by its node group's tag, as the Modify menu finds it to recall it. Blender's Shade
# Auto Smooth adds a node group with no tag, so it is found by its name, which Blender may give a numbered suffix.
def is_smooth_by_angle_modifier(modifier: Modifier) -> bool:
    if not isinstance(modifier, NodesModifier) or modifier.node_group is None:
        return False

    group = modifier.node_group
    blender_name = node_groups_config.BLENDER_SMOOTH_BY_ANGLE

    return (
        (group.get(node_groups_config.ASSET_KEY) or {}).get("name") == node_groups_config.SMOOTH_BY_ANGLE
        or group.name == blender_name
        or group.name.startswith(f"{blender_name}.")
    )


def has_smooth_by_angle(obj: Object) -> bool:
    return has_modifier(obj, is_smooth_by_angle_modifier)
