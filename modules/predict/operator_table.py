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


from ...common.host import Icon
from ..core.operator_registry import OPERATORS as ROWS, OperatorRow
from .relay_tokens import DATA, MODIFIERS, EDIT_OBJECT, BEVEL_LIMITS
from ...common.predict_tokens import MESH, EDGES, FACES, SHAPE, OBJECTS, VERTICES, SELECTION, INTERSECTION
from ...common.predict_tables import (
    MENU_OPERATOR, TokenMatch, OperatorEntry, ModeOperators, OperatorTable, make_operator_entry,
)


# Each operator set is named by its row in the operator registry, which gives the entry its operator, label, icon
# and properties. Predictions are sorted by score, highest first, so the scores set the order they are listed in.
def entry(row_key: str, score: int, match_tokens: list[TokenMatch]) -> dict[str, OperatorEntry | None]:
    row = ROWS[row_key]
    built = make_operator_entry(
        row.idname, row.label, row.icon, score,
        params=dict(row.properties), match_tokens=match_tokens, prediction_invoke=True,
    )

    return {"DEFAULT": built}


# A predicted menu is drawn as a link to it.
def menu_entry(
    idname: str, label: str, icon: Icon, score: int, match_tokens: list[TokenMatch],
) -> dict[str, OperatorEntry | None]:
    built = make_operator_entry(MENU_OPERATOR, label, icon, score, params={"name": idname}, match_tokens=match_tokens)

    return {"DEFAULT": built}


OBJECT_OPERATORS: ModeOperators = {
    "create_vertex": entry("create_vertex", 100, [SELECTION.NONE]),
    "create_plane": entry("create_plane", 90, [SELECTION.NONE]),
    "create_cube": entry("create_cube", 80, [SELECTION.NONE]),
    "draw_shape": entry("draw_shape", 70, [SELECTION.NONE]),
    "path_extrude": entry("path_extrude", 100, [SHAPE.PLANAR_EDGE_CHAINS]),
    "solidify": entry("solidify", 110, [SHAPE.PLANAR_SURFACE, SHAPE.OPEN_SURFACE]),
    "revolve": entry("revolve", 90, [SHAPE.PLANAR_EDGE_CHAINS, SHAPE.PLANAR_SURFACE]),
    "path_smooth": entry("path_smooth", 80, [SHAPE.EDGE_CHAINS]),
    "vertex_bevel": entry("vertex_bevel", 80, [SHAPE.RECTANGLE, BEVEL_LIMITS.SHARED_VERTEX_LIMIT]),
    "edge_bevel": entry("edge_bevel", 100, [SHAPE.NON_PLANAR_SURFACE, BEVEL_LIMITS.SHARED_EDGE_LIMIT]),
    "circular_array": entry(
        "circular_array", 90,
        [(SHAPE.NON_PLANAR_SURFACE, SELECTION.SINGLE), (SHAPE.NON_PLANAR_SURFACE, SELECTION.PAIR)],
    ),
    "linear_array": entry("linear_array", 80, [SHAPE.NON_PLANAR_SURFACE]),
    "mirror": entry("mirror", 70, [SHAPE.NON_PLANAR_SURFACE]),
    "weld": entry("weld", 300, [SHAPE.HAS_OVERLAPPING_VERTICES]),
    "boolean_difference": entry("boolean_difference", 200, [INTERSECTION.WITH_ACTIVE]),
    "boolean_intersect": entry("boolean_intersect", 190, [INTERSECTION.WITH_ACTIVE]),
    "boolean_union": entry("boolean_union", 180, [INTERSECTION.WITH_ACTIVE]),
    "smooth_by_angle": entry("smooth_by_angle", 30, [MODIFIERS.SMOOTH_BY_ANGLE_MISSING]),
    "weighted_normals": entry("weighted_normals", 30, [MODIFIERS.WEIGHTED_NORMAL_MISSING]),
    "name_sync": entry("name_sync", 20, [DATA.NAME_SYNCABLE]),
    # The align tools pick elements on the active object to place the other selected object, so the
    # active object must be a selected mesh. The menu's score is the lowest, so it is always listed last.
    "align_menu": menu_entry(
        "RELAY_MT_align", "Align", "PIVOT_ACTIVE", 10, [(SELECTION.PAIR, OBJECTS.TARGET_IS_TYPE_MESH)],
    ),
}

# Each select mode with a selection in it, as `MESH` tokens. The mesh tokens describe the active object's selection.
ANY_SELECTED = (
    (MESH.IS_VERTEX_MODE, MESH.HAS_SELECTED_VERTICES),
    (MESH.IS_EDGE_MODE, MESH.HAS_SELECTED_EDGES),
    (MESH.IS_FACE_MODE, MESH.HAS_SELECTED_FACES),
)


def with_tokens(matches: tuple[tuple[str, ...], ...], *tokens: str) -> list[TokenMatch]:
    return [(*match, *tokens) for match in matches]


# Every tool here but Set Origin edits one mesh, so it needs exactly one selected mesh. The tools that set a length
# cancel unless each element they move has a length or an area and shares no vertex with another, so their tokens check
# the same. If several select modes are active, the mesh attribute is created in the first one, where the selection is.
EDIT_MESH_OPERATORS: ModeOperators = {
    "set_vertex_distance": entry(
        "set_vertex_distance", 100, [(VERTICES.SELECTION_IS_NON_COINCIDENT_PAIR, EDIT_OBJECT.SINGLE_MESH)],
    ),
    "set_edge_length": entry("set_edge_length", 100, [(EDGES.SELECTION_IS_SEPARATE, EDIT_OBJECT.SINGLE_MESH)]),
    "set_quad_size": entry("set_quad_size", 100, [(FACES.SELECTION_IS_SEPARATE_QUADS, EDIT_OBJECT.SINGLE_MESH)]),
    "mark_sharp_and_seam": entry(
        "mark_sharp_and_seam", 90, [(EDGES.SELECTION_LACKS_SHARP_OR_SEAM, EDIT_OBJECT.SINGLE_MESH)],
    ),
    "set_origin": entry("set_origin", 50, with_tokens(ANY_SELECTED, EDIT_OBJECT.UNSHARED_DATA)),
    "id_material_menu": menu_entry(
        "RELAY_MT_id_material", "Assign ID Material", "MATERIAL", 40,
        [(MESH.IS_FACE_MODE, MESH.HAS_SELECTED_FACES, EDIT_OBJECT.SINGLE_MESH, EDIT_OBJECT.HAS_MATERIAL_SLOTS)],
    ),
    "create_vertex_group": entry(
        "create_vertex_group", 30, [(MESH.IS_VERTEX_MODE, MESH.HAS_SELECTED_VERTICES, EDIT_OBJECT.SINGLE_MESH)],
    ),
    "create_mesh_attribute": entry("create_mesh_attribute", 20, with_tokens(ANY_SELECTED, EDIT_OBJECT.SINGLE_MESH)),
}

OPERATORS: OperatorTable = {"OBJECT": OBJECT_OPERATORS, "EDIT_MESH": EDIT_MESH_OPERATORS}

# A prediction is a copy of its entry, so its row is found again by the operator and label
# the entry was built from. A menu has no row, because the predict menu draws it as a link.
ROW_KEYS = {
    (built["operator"], built["text"]): row_key
    for mode_operators in OPERATORS.values()
    for row_key, variants in mode_operators.items()
    for built in variants.values()
    if built is not None and built["operator"] != MENU_OPERATOR
}


def prediction_row(prediction: OperatorEntry) -> OperatorRow:
    return ROWS[ROW_KEYS[(prediction["operator"], prediction["text"])]]
