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


from ...common.predict_tokens import TokenBase, token


# Facts about Relay's own modifiers and tools, which Relay's predictors read in
# Python. The families are Relay's own, so `common`'s analysers produce none of them.
class MODIFIERS(TokenBase):
    # A selected mesh with faces, once its modifiers are applied, has no smooth by angle modifier, Relay's or Blender's.
    SMOOTH_BY_ANGLE_MISSING = token("MODIFIERS", "SMOOTH_BY_ANGLE_MISSING")
    # A selected mesh with a smooth by angle modifier has no weighted normal modifier.
    WEIGHTED_NORMAL_MISSING = token("MODIFIERS", "WEIGHTED_NORMAL_MISSING")


# Facts about the limits the bevel tools list, which are the
# weight attributes and vertex groups every selected mesh has.
class BEVEL_LIMITS(TokenBase):
    # Every selected mesh has the same Relay vertex attribute or vertex group, so Vertex Bevel can be limited by it.
    SHARED_VERTEX_LIMIT = token("BEVEL_LIMITS", "SHARED_VERTEX_LIMIT")
    # Every selected mesh has the same Relay edge attribute, so Edge Bevel can be limited by it.
    SHARED_EDGE_LIMIT = token("BEVEL_LIMITS", "SHARED_EDGE_LIMIT")


class DATA(TokenBase):
    # A selected object's data is named differently, and Name Sync can rename it to match.
    NAME_SYNCABLE = token("DATA", "NAME_SYNCABLE")


# Facts about the objects in edit mode that decide whether Relay's mesh tools can run, beyond their selection.
class EDIT_OBJECT(TokenBase):
    # Exactly one object is selected, and it is a mesh, as the tools that edit one mesh need.
    SINGLE_MESH = token("EDIT_OBJECT", "SINGLE_MESH")
    # The edit object's mesh is not shared with another object, so Set Origin can move its vertices.
    UNSHARED_DATA = token("EDIT_OBJECT", "UNSHARED_DATA")
    # The edit object has a material slot, which an ID material needs before it can be assigned to faces.
    HAS_MATERIAL_SLOTS = token("EDIT_OBJECT", "HAS_MATERIAL_SLOTS")
