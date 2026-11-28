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


from math import radians
from typing import NamedTuple


class LightLayout(NamedTuple):
    name: str
    distance_factor: float
    size_factor: float
    power_factor: float


RIG_NAME = "Light Rig"

EMPTY_DISPLAY_TYPE = "SPHERE"
EMPTY_RADIUS_SCALE = 0.25

TRACK_AXIS = "TRACK_NEGATIVE_Z"

# The rig is sized from the radius of its target. The default distance is well outside that radius, so the lights
# start clear of the geometry, and the minimum distance keeps them outside it however far the distance is reduced.
DISTANCE_SCALE = 2.5

# The fill light is the closest light, and its distance can also be jittered inward. The minimum
# distance allows for both, so that the fill stays outside the geometry at the lowest distance setting.
DISTANCE_FLOOR_SCALE = 1.25

SOFTNESS_SCALE = 0.75

# Area lights fall off with the square of the distance, so a rig around a larger object needs more power to
# look the same. The power's step sizes are fractions of that default power instead of a fixed number of watts.
POWER_SCALE = 30.0
POWER_STEP_FRACTION = 0.05
POWER_FINE_STEP_FRACTION = 0.01

# If the selection has no size, such as a single empty, every scale here would
# be zero. This minimum radius is used instead, so the rig is still usable.
MINIMUM_RADIUS = 0.1

# A ray only needs to show a direction from the target, not reach the light, so it
# is drawn at a fraction of the indicator size to keep it from crossing the model.
RAY_LENGTH_SCALE = 0.5

# Elevation and rim height are offsets from the rolled positions of the lights, so both
# start at zero. Randomizing the rig rolls new heights and sets both offsets back to zero.
DEFAULT_ELEVATION = 0.0
MINIMUM_ELEVATION = radians(-80.0)
MAXIMUM_ELEVATION = radians(80.0)

DEFAULT_RIM_HEIGHT = 0.0
MINIMUM_RIM_HEIGHT = radians(-80.0)
MAXIMUM_RIM_HEIGHT = radians(80.0)

DEFAULT_CONTRAST = 0.3
MINIMUM_CONTRAST = 0.0
MAXIMUM_CONTRAST = 1.0

# The preview mutes the other two lights and turns the key light pure
# red, so the area that the key alone lights is easy to see on the model.
KEY_PREVIEW_HUE = 0.0
KEY_PREVIEW_SATURATION = 1.0

# The key light is always on the -Y axis, so only the rotation setting decides
# which way the rig faces. The roll places the other lights relative to the key.
KEY_AZIMUTH = 0.0

# The fill light is placed to one side of the key, far enough around to show the shape of the form instead
# of flattening it. The roll picks which side, and either side works because the whole rig can be rotated.
MINIMUM_FILL_AZIMUTH = radians(45.0)
MAXIMUM_FILL_AZIMUTH = radians(90.0)

# The rim light is opposite the key on the +Y axis, where it lights the edges that separate a subject
# from its background. The roll moves it to either side of that axis, so that rolls do not repeat.
RIM_AZIMUTH = radians(180.0)
RIM_AZIMUTH_SPREAD = radians(45.0)

# Height has the most effect on a rig's look, so the elevation ranges are wide. The rim light has the widest range and
# goes lowest, while the key and fill stay mostly above the subject, because lighting from below looks very different.
MINIMUM_KEY_ELEVATION = radians(10.0)
MAXIMUM_KEY_ELEVATION = radians(45.0)

MINIMUM_FILL_ELEVATION = radians(-5.0)
MAXIMUM_FILL_ELEVATION = radians(25.0)

MINIMUM_RIM_ELEVATION = radians(-30.0)
MAXIMUM_RIM_ELEVATION = radians(55.0)

DISTANCE_JITTER = 0.12
POWER_JITTER = 0.15

KEY_LAYOUT = LightLayout("Key Light", 1.0, 1.0, 1.0)
FILL_LAYOUT = LightLayout("Fill Light", 0.95, 0.8, 1.0)
RIM_LAYOUT = LightLayout("Rim Light", 1.15, 0.55, 0.65)

LAYOUTS = (KEY_LAYOUT, FILL_LAYOUT, RIM_LAYOUT)

# The hue is an angle, so it works as a turn around the colour wheel and wraps around like the rig's
# rotation does. The default is a warm hue, because most lighting starts with a warm key light.
DEFAULT_HUE = radians(40.0)

ANALOGOUS = "ANALOGOUS"
COMPLEMENTARY = "COMPLEMENTARY"
SPLIT_COMPLEMENTARY = "SPLIT_COMPLEMENTARY"
TRIADIC = "TRIADIC"

HARMONIES = {
    "Complementary": COMPLEMENTARY,
    "Split Complementary": SPLIT_COMPLEMENTARY,
    "Analogous": ANALOGOUS,
    "Triadic": TRIADIC,
}

# Each harmony sets the fill and rim hues, in degrees from the key hue. The key
# hue can be changed directly, so one pair of offsets for each harmony is enough.
HARMONY_OFFSETS = {
    ANALOGOUS: (40.0, 85.0),
    COMPLEMENTARY: (20.0, 180.0),
    SPLIT_COMPLEMENTARY: (25.0, 150.0),
    TRIADIC: (120.0, 240.0),
}

# The rim light is the most saturated, because its only job is to separate the subject from the background.
# The fill's saturation is a fraction of the key's, so the fill always stays less saturated than the key.
KEY_SATURATION = 0.5
RIM_SATURATION = 0.9
FILL_SATURATION_FRACTION = 0.4

DEGREES_PER_TURN = 360.0
