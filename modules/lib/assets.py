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


import os
import bpy

from typing import cast
from bpy.types import NodesModifier, NodeTree, Object

from ..config import node_groups as node_groups_config


# A user's node group can have the same name as one of Relay's, so
# Relay's groups are found by their asset tag instead of by name.
def find_loaded_group(name: str) -> NodeTree | None:
    for group in bpy.data.node_groups:
        tag = group.get(node_groups_config.ASSET_KEY)

        if tag is not None and tag.get("name") == name:
            return group

    return None


def load_node_group(name: str) -> NodeTree:
    existing = find_loaded_group(name)

    if existing is not None:
        return existing

    library = node_groups_config.ASSET_LIBRARY
    library_name = os.path.basename(library)

    # The stubs declare `libraries.load` as returning `None`, but Blender returns a context manager.
    with bpy.data.libraries.load(library, link=False) as (source, target):  # pyright: ignore[reportGeneralTypeIssues]
        if name not in source.node_groups:
            raise KeyError(f"{name} is not in {library_name}")

        target.node_groups = [name]

    # When the `with` block exits, Blender replaces the names in `target.node_groups`
    # with the loaded node groups, so the first entry is now a `NodeTree`.
    group = cast(NodeTree, target.node_groups[0])

    # Loaded groups are only found by their tag, so a group without the tag would be
    # loaded again on every invoke. The copy is removed and an error is raised instead.
    if (group.get(node_groups_config.ASSET_KEY) or {}).get("name") != name:
        bpy.data.node_groups.remove(group)
        raise ValueError(f"{name} in {library_name} is missing its {node_groups_config.ASSET_KEY} tag")

    group.use_fake_user = True

    return group


def add_nodes_modifier(target: Object, name: str) -> NodesModifier:
    # The node group keeps its `Relay.` prefix, but the modifier's name leaves it out to keep the recall menu narrow.
    modifier_name = name.removeprefix(node_groups_config.ASSET_PREFIX)
    modifier = cast(NodesModifier, target.modifiers.new(name=modifier_name, type="NODES"))
    modifier.node_group = load_node_group(name)

    modifier.show_group_selector = False

    # Older Blender versions, and the 4.5 stubs, do not have the
    # manage panel toggle, so it is only set if the modifier has it.
    if hasattr(modifier, "show_manage_panel"):
        modifier.show_manage_panel = False  # pyright: ignore[reportAttributeAccessIssue]

    return modifier
