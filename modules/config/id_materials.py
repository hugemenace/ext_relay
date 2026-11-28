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


from typing import NamedTuple


class IdMaterial(NamedTuple):
    key: str
    label: str
    color: tuple[int, int, int]

    @property
    def material_name(self) -> str:
        return f"{MATERIAL_PREFIX}{self.label}"

    @property
    def icon_name(self) -> str:
        return f"{ICON_PREFIX}{self.key}"


MATERIAL_PREFIX = "ID Material "
ICON_PREFIX = "ID_MAT_"

# The palette is Sasha Trubetskoy's 20 distinct colours, chosen to be
# easy to tell apart. White and black are added to make 22 swatches.
#
# Reference: https://sashamaps.net/docs/resources/20-colors/
ID_MATERIALS: tuple[IdMaterial, ...] = (
    IdMaterial("RED", "Red", (230, 25, 75)),
    IdMaterial("GREEN", "Green", (60, 180, 75)),
    IdMaterial("YELLOW", "Yellow", (255, 225, 25)),
    IdMaterial("BLUE", "Blue", (0, 130, 200)),
    IdMaterial("ORANGE", "Orange", (245, 130, 48)),
    IdMaterial("PURPLE", "Purple", (145, 30, 180)),
    IdMaterial("CYAN", "Cyan", (70, 240, 240)),
    IdMaterial("MAGENTA", "Magenta", (240, 50, 230)),
    IdMaterial("LIME", "Lime", (210, 245, 60)),
    IdMaterial("PINK", "Pink", (250, 190, 212)),
    IdMaterial("TEAL", "Teal", (0, 128, 128)),
    IdMaterial("LAVENDER", "Lavender", (220, 190, 255)),
    IdMaterial("BROWN", "Brown", (170, 110, 40)),
    IdMaterial("BEIGE", "Beige", (255, 250, 200)),
    IdMaterial("MAROON", "Maroon", (128, 0, 0)),
    IdMaterial("MINT", "Mint", (170, 255, 195)),
    IdMaterial("OLIVE", "Olive", (128, 128, 0)),
    IdMaterial("APRICOT", "Apricot", (255, 215, 180)),
    IdMaterial("NAVY", "Navy", (0, 0, 128)),
    IdMaterial("GREY", "Grey", (128, 128, 128)),
    IdMaterial("WHITE", "White", (255, 255, 255)),
    IdMaterial("BLACK", "Black", (0, 0, 0)),
)

ID_MATERIALS_BY_KEY = {material.key: material for material in ID_MATERIALS}

SPECULAR_INTENSITY = 0.5
ROUGHNESS = 0.75
