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


from typing import Optional

from ...common.keymaps import Key, Mode, Binding, Modifiers


MODES = (
    Mode("Object Mode", "Object Mode", "OBJECT_DATAMODE"),
    Mode("Mesh", "Edit Mode", "EDITMODE_HLT"),
)


def menu_binding(label: str, menu: str, keymap: str, key: Key, modifiers: Optional[Modifiers] = None) -> Binding:
    return Binding(label, "wm.relay_call_menu", keymap, key, modifiers=modifiers or {}, properties={"name": menu})


BINDINGS = (
    Binding("Toggle Utils", "object.relay_toggle_utils", "Object Mode", "T", modifiers={"shift": True}),
    Binding("Capture Utils", "object.relay_capture_utils", "Object Mode", "T", modifiers={"shift": True, "alt": True}),
    menu_binding("Create Menu", "RELAY_MT_main", "Object Mode", "F"),
    menu_binding("Create Menu", "RELAY_MT_main", "Mesh", "F"),
    menu_binding("Modify Menu", "RELAY_MT_modify", "Object Mode", "F", {"shift": True}),
    menu_binding("Modify Menu", "RELAY_MT_modify", "Mesh", "F", {"shift": True}),
    menu_binding("Scene Menu", "RELAY_MT_scene", "Object Mode", "V", {"alt": True}),
)
