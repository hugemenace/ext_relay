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

from mathutils import Matrix
from typing import Any, cast
from collections.abc import Iterator
from bpy.types import Context, Modifier, NodesModifier, NodeTreeInterfaceSocket, LayerObjects, Object, SceneObjects

from ...common.node_groups import find_node_input


UtilSnapshot = tuple[Object, Object | None, Matrix, dict[str, Any]]


def _layer_objects(context: Context) -> LayerObjects:
    view_layer = context.view_layer
    assert view_layer is not None

    return view_layer.objects


def _scene_objects(context: Context) -> SceneObjects:
    scene = context.scene
    assert scene is not None

    return scene.objects


def is_util_object(context: Context, obj: Object) -> bool:
    if obj.name not in _layer_objects(context):
        return False

    if obj.type == "EMPTY" and obj.instance_type == "NONE" and obj.empty_display_type != "IMAGE":
        return True

    if obj.type == "MESH" and (obj.display_type == "WIRE" or obj.display_type == "BOUNDS"):
        return True

    if obj.type == "LATTICE":
        return True

    return False


def get_view_layer_utils(context: Context) -> list[Object]:
    return [obj for obj in _layer_objects(context) if is_util_object(context, obj)]


def object_pointers_in(datum: Any) -> Iterator[Object]:
    if datum is None:
        return

    for prop in datum.bl_rna.properties:
        if prop.type == "POINTER" and prop.fixed_type.identifier == "Object":
            yield getattr(datum, prop.identifier)
        elif prop.type == "COLLECTION":
            for item in getattr(datum, prop.identifier):
                yield from object_pointers_in(item)


# The generic property scan cannot see a Geometry Nodes modifier's object inputs,
# so this reads the node group's inputs and returns the ones that hold an object.
def geometry_nodes_objects(mod: Modifier) -> Iterator[Object]:
    if not isinstance(mod, NodesModifier) or not mod.node_group:
        return

    assert mod.node_group.interface is not None
    for item in mod.node_group.interface.items_tree:
        if isinstance(item, NodeTreeInterfaceSocket) and item.in_out == "INPUT":
            value = find_node_input(mod, item.identifier)

            if isinstance(value, bpy.types.Object):
                yield value


# A driver can refer to an object through one of its variables, which the generic
# scan cannot see, so this returns the objects that the drivers' variables refer to.
def driver_objects(obj: Object) -> Iterator[Object]:
    animation_data = obj.animation_data

    if not animation_data:
        return

    for fcurve in animation_data.drivers:
        assert fcurve.driver is not None
        for variable in fcurve.driver.variables:
            for target in variable.targets:
                if target.id_type == "OBJECT":
                    yield cast(Object, target.id)


def referenced_objects(obj: Object) -> Iterator[Object | None]:
    yield obj.parent

    for mod in obj.modifiers:
        yield from object_pointers_in(mod)
        yield from geometry_nodes_objects(mod)

    for constraint in obj.constraints:
        yield from object_pointers_in(constraint)

    for particle_system in obj.particle_systems:
        yield from object_pointers_in(particle_system.settings)

    if obj.rigid_body_constraint:
        yield from object_pointers_in(obj.rigid_body_constraint)

    yield from driver_objects(obj)


# `referenced_objects` only finds the utils that this object refers to. A util
# can also be a child of the object, so its children are included as well.
def utils_referenced_by(context: Context, obj: Object) -> set[Object]:
    referenced = {target for target in referenced_objects(obj) if target and is_util_object(context, target)}

    for child in obj.children:
        if is_util_object(context, child):
            referenced.add(child)

    return referenced


def util_references(context: Context) -> list[tuple[Object, Object]]:
    references = []

    for obj in _scene_objects(context):
        for target in referenced_objects(obj):
            if target and target is not obj and is_util_object(context, target):
                references.append((obj, target))

    return references


def objects_referenced_by_util(context: Context, util: Object) -> list[Object]:
    return [obj for obj in _scene_objects(context) if obj is not util and util in referenced_objects(obj)]


def util_is_orphaned(context: Context, util: Object) -> bool:
    return is_util_object(context, util) and not objects_referenced_by_util(context, util)


# Removing one isolated util can leave another util with no references. A util is only kept
# if an object that is not isolated refers to it, so the check repeats until nothing changes.
def get_isolated_utils(context: Context) -> list[Object]:
    references = util_references(context)
    isolated = {obj for obj in _layer_objects(context) if is_util_object(context, obj)}

    while True:
        kept = {target for referrer, target in references if referrer not in isolated}
        survivors = isolated & kept

        if not survivors:
            break

        isolated -= survivors

    return [obj for obj in _layer_objects(context) if obj in isolated]


# The capture walk only goes from an object to the utils it uses, so it never reaches the base object of a selected
# util. The base objects are found first and the walk starts from them, so the util's sibling utils are captured too.
def selection_walk_roots(context: Context) -> set[Object]:
    selected = context.selected_objects or []
    roots = set(selected)
    pending = [obj for obj in selected if is_util_object(context, obj)]

    while pending:
        util = pending.pop()

        for base in objects_referenced_by_util(context, util):
            if base not in roots:
                roots.add(base)

                if is_util_object(context, base):
                    pending.append(base)

    return roots


def get_selected_object_utils(context: Context) -> list[Object]:
    associated: set[Object] = set()
    pending = [util for obj in selection_walk_roots(context) for util in utils_referenced_by(context, obj)]

    while pending:
        util = pending.pop()

        if util in associated:
            continue

        associated.add(util)
        pending.extend(utils_referenced_by(context, util))

    return [obj for obj in _layer_objects(context) if obj in associated]


def set_util_hidden(obj: Object, hidden: bool) -> None:
    obj.hide_set(hidden)
    obj.hide_viewport = hidden


# `set_util` writes these fields, and `snapshot_util` reads the same
# fields, so a newly added field is always included in the snapshot.
def util_state(util: bool = True) -> dict[str, Any]:
    return {
        "display_type": "WIRE" if util else "SOLID",
        "hide_render": util,
        "visible_camera": not util,
        "visible_diffuse": not util,
        "visible_glossy": not util,
        "visible_shadow": not util,
        "visible_transmission": not util,
        "visible_volume_scatter": not util,
    }


def set_util(obj: Object, util: bool = True) -> None:
    for field, value in util_state(util).items():
        setattr(obj, field, value)


# Making an object a util changes its display settings and its
# parenting, so the snapshot records both for a cancel to restore.
def snapshot_util(util: Object) -> UtilSnapshot:
    fields = {field: getattr(util, field) for field in util_state()}

    return util, util.parent, util.matrix_parent_inverse.copy(), fields


def restore_util(snapshot: UtilSnapshot) -> None:
    util, parent, matrix_parent_inverse, fields = snapshot

    for field, value in fields.items():
        setattr(util, field, value)

    util.parent = parent
    util.matrix_parent_inverse = matrix_parent_inverse
