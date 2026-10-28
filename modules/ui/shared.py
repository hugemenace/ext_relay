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


from typing import Union, Optional, NamedTuple
from bpy.types import Context, UILayout, OperatorProperties

from ...common.host import Icon
from ...common.attributes import is_select_mode
from ..core.base_modal_operator import BaseModalOperator
from ..core.operator_registry import OperatorRow, operator_item, operator_class


class Submenu(NamedTuple):
    bl_idname: str
    label: str
    icon: Icon


class SelectMode(NamedTuple):
    sequences: tuple[str, ...]
    items: tuple["MenuItem", ...]


SEPARATOR = None

DrawableItem = Optional[Union[str, Submenu]]
MenuItem = Union[DrawableItem, SelectMode]
MenuItems = Union[tuple[MenuItem, ...], dict[str, tuple[MenuItem, ...]]]


def by_mode(
    object_mode: tuple[MenuItem, ...] = (),
    edit_mesh: tuple[MenuItem, ...] = (),
) -> dict[str, tuple[MenuItem, ...]]:
    return {"OBJECT": object_mode, "EDIT_MESH": edit_mesh}


def in_select_mode(sequences: Union[str, tuple[str, ...]], *items: MenuItem) -> SelectMode:
    return SelectMode((sequences,) if isinstance(sequences, str) else sequences, items)


# More than one mesh select mode can be active at once, so an entry is shown if any of its select modes is active.
def visible_items(items: tuple[MenuItem, ...]) -> list[DrawableItem]:
    visible: list[DrawableItem] = []

    for item in items:
        if isinstance(item, SelectMode):
            if any(is_select_mode(sequence) for sequence in item.sequences):
                visible.extend(visible_items(item.items))
            continue

        visible.append(item)

    return visible


# Hiding an item can leave a separator at the start or end of the menu, or next to
# another separator, so the separators are tidied up once the visible items are known.
def collapse_separators(items: list[DrawableItem]) -> list[DrawableItem]:
    collapsed: list[DrawableItem] = []

    for item in items:
        if item is SEPARATOR and (not collapsed or collapsed[-1] is SEPARATOR):
            continue

        collapsed.append(item)

    if collapsed and collapsed[-1] is SEPARATOR:
        collapsed.pop()

    return collapsed


# Blender takes a built-in icon by name and a custom icon by ID, and does not
# accept both at once, so a row with an icon loader passes only `icon_value`.
def draw_operator_button(layout: UILayout, row: OperatorRow) -> OperatorProperties:
    label, icon = row.resolved_display()

    if row.icon_loader is not None:
        return layout.operator(row.idname, text=label, icon_value=row.resolved_icon_value())

    return layout.operator(row.idname, text=label, icon=icon)


# Blender keeps operator properties between menu uses, so a button that does not set the recall properties would get
# whatever an earlier Ctrl-click left. The shared defaults are set first, so a create button always starts clean.
def draw_operator(layout: UILayout, row: OperatorRow) -> OperatorProperties:
    idname = row.idname
    layout.operator_context = "INVOKE_DEFAULT"
    operator = draw_operator_button(layout, row)
    operator_type = operator_class(idname)

    defaults = {name: prop.keywords.get("default") for name, prop in BaseModalOperator.SHARED_PROPERTIES.items()}
    defaults.update(getattr(operator_type, "MENU_RESET_PROPERTIES", {}))

    for name, value in defaults.items():
        if hasattr(operator, name):
            setattr(operator, name, value)

    for name, value in row.resolved_properties().items():
        setattr(operator, name, value)

    return operator


def draw_items(layout: UILayout, context: Context, items: MenuItems, columns: int = 1) -> None:
    for_mode = items.get(context.mode, ()) if isinstance(items, dict) else items
    resolved = collapse_separators(visible_items(for_mode))

    if columns > 1:
        layout = layout.grid_flow(columns=columns, even_columns=True)

    for item in resolved:
        if item is None:
            layout.separator()
        elif isinstance(item, Submenu):
            layout.menu(item.bl_idname, text=item.label, icon=item.icon)
        else:
            draw_operator(layout, operator_item(item))
