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


import enum
import string

from typing import Literal, NamedTuple


NumberSubtype = Literal["NONE", "FACTOR", "PIXEL"]


class ModifierKey(enum.Flag):
    NONE = 0
    SHIFT = enum.auto()
    CTRL = enum.auto()
    ALT = enum.auto()


class ModalSetting(NamedTuple):
    attribute: str
    label: str
    description: str
    default: float
    minimum: float
    maximum: float
    subtype: NumberSubtype
    precision: int


MOUSE_BASE_SENSITIVITY = ModalSetting(
    "modal_mouse_base_sensitivity", "Base Sensitivity",
    "How far a value travels for each pixel the mouse is dragged",
    0.001, 0.0001, 0.01, "NONE", 4)

MOUSE_FINE_SENSITIVITY_SCALAR = ModalSetting(
    "modal_mouse_fine_sensitivity_scalar", "Fine Sensitivity",
    "How much the base sensitivity is scaled down while a fine adjustment is held",
    0.1, 0.01, 1.0, "FACTOR", 3)

MOUSE_STEP_DISTANCE = ModalSetting(
    "modal_mouse_step_distance", "Step Distance",
    "How far the mouse is dragged, in pixels, before a stepped value moves once",
    120.0, 10.0, 500.0, "PIXEL", 0)

SETTINGS = (MOUSE_BASE_SENSITIVITY, MOUSE_FINE_SENSITIVITY_SCALAR, MOUSE_STEP_DISTANCE)

ZOOM_SENSITIVITY = 0.002

# The mouse wheel has no drag distance, so each notch is treated as a fixed drag distance and passed through the same
# zoom curve as a middle mouse drag. This value gives a step close to Blender's own, about fifteen percent per notch.
WHEEL_ZOOM_STEP = 120

# An operator that picks elements with the mouse cannot also confirm with a click, so the reduced set
# leaves out the left mouse button. Every other modal operator uses `FINISH_KEYS`, which includes it.
FINISH_KEYS_REDUCED = {
    ("RET", ModifierKey.NONE),
    ("NUMPAD_ENTER", ModifierKey.NONE),
    ("SPACE", ModifierKey.NONE),
}

FINISH_KEYS = FINISH_KEYS_REDUCED | {
    ("LEFTMOUSE", ModifierKey.NONE),
}

PICK_KEYS = {
    ("LEFTMOUSE", ModifierKey.NONE),
}

PICK_ALTERNATE_KEYS = {
    ("LEFTMOUSE", ModifierKey.ALT),
}

UNDO_KEYS = {
    ("Z", ModifierKey.NONE),
}

CANCEL_KEYS = {
    ("RIGHTMOUSE", ModifierKey.NONE),
    ("ESC", ModifierKey.NONE),
}

RETRACT_KEYS = {
    ("RIGHTMOUSE", ModifierKey.NONE),
}

STEP_UP_KEYS = {
    ("WHEELUPMOUSE", ModifierKey.NONE),
    ("RIGHT_ARROW", ModifierKey.NONE),
}

STEP_DOWN_KEYS = {
    ("WHEELDOWNMOUSE", ModifierKey.NONE),
    ("LEFT_ARROW", ModifierKey.NONE),
}

FINE_STEP_UP_KEYS = {
    (key, ModifierKey.SHIFT) for key, _ in STEP_UP_KEYS
}

FINE_STEP_DOWN_KEYS = {
    (key, ModifierKey.SHIFT) for key, _ in STEP_DOWN_KEYS
}

RESET_KEYS = {
    ("X", ModifierKey.NONE),
}

NAVIGATION_TOGGLE_KEYS = {
    ("ACCENT_GRAVE", ModifierKey.NONE),
}

NAVIGATION_CANCEL_KEYS = {
    ("ESC", ModifierKey.NONE),
}

MESH_ANALYSIS_SHORTCUT = "M"

# Property shortcuts take their letter from the property's label, so they must avoid
# the letters that the modal already uses, including the mesh analysis toggle's letter.
SHORTCUT_RESERVED_LETTERS = {"X", "Z", MESH_ANALYSIS_SHORTCUT}

CYCLE_NEXT_KEYS = {
    ("TAB", ModifierKey.NONE),
    ("DOWN_ARROW", ModifierKey.NONE),
}
CYCLE_PREVIOUS_KEYS = {
    ("TAB", ModifierKey.SHIFT),
    ("UP_ARROW", ModifierKey.NONE),
}

TYPED_INPUT_CLEAR_KEYS = {
    ("X", ModifierKey.NONE),
    ("BACK_SPACE", ModifierKey.SHIFT),
    ("DEL", ModifierKey.SHIFT),
    ("BACK_SPACE", ModifierKey.CTRL),
    ("DEL", ModifierKey.CTRL),
}

TYPED_INPUT_BACKSPACE_KEYS = {
    ("BACK_SPACE", ModifierKey.NONE)
}

TYPED_INPUT_DELETE_KEYS = {
    ("DEL", ModifierKey.NONE)
}

TYPED_INPUT_CURSOR_LEFT_KEYS = {
    ("LEFT_ARROW", ModifierKey.NONE)
}

TYPED_INPUT_CURSOR_RIGHT_KEYS = {
    ("RIGHT_ARROW", ModifierKey.NONE)
}

TYPED_INPUT_KEYS = {
    "ZERO": "0", "ONE": "1", "TWO": "2", "THREE": "3", "FOUR": "4",
    "FIVE": "5", "SIX": "6", "SEVEN": "7", "EIGHT": "8", "NINE": "9",
    "NUMPAD_0": "0", "NUMPAD_1": "1", "NUMPAD_2": "2", "NUMPAD_3": "3", "NUMPAD_4": "4",
    "NUMPAD_5": "5", "NUMPAD_6": "6", "NUMPAD_7": "7", "NUMPAD_8": "8", "NUMPAD_9": "9",
    "PERIOD": ".", "NUMPAD_PERIOD": ".", "MINUS": "-", "NUMPAD_MINUS": "-",
}

# X and Z still clear a typed value and undo, so they are left out
# of the letters that can name a unit. No unit uses either letter.
_TYPING_COMMAND_LETTERS = {
    key for key, modifiers in TYPED_INPUT_CLEAR_KEYS | UNDO_KEYS if modifiers == ModifierKey.NONE
}

TYPED_INPUT_UNIT_KEYS = {
    letter: letter.lower()
    for letter in string.ascii_uppercase
    if letter not in _TYPING_COMMAND_LETTERS
} | {"QUOTE": "'"}

TYPED_INPUT_SHIFTED_UNIT_KEYS = TYPED_INPUT_UNIT_KEYS | {"QUOTE": '"'}
