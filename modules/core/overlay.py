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


import blf
import bpy
import enum

from bpy.types import Area, Region
from typing import NamedTuple, Optional, Union

from ..config import theme as theme_config
from ..preferences.theme import theme_color
from ..config import overlay as overlay_config
from ...common.drawing import draw_rounded_rect
from ..preferences.overlay import overlay_setting


class Segment(NamedTuple):
    text: str
    alpha: float


class Indicator(NamedTuple):
    glyph: str
    color: tuple[float, ...]
    size: float
    gap: float
    x_offset: float
    y_offset: float


# The status line is a list of segments so that each segment can have its own alpha. Every other line is a plain string.
class Line(NamedTuple):
    text: Union[str, list[Segment]]
    color: tuple[float, ...]
    alpha: float
    size: float
    height: float
    indicator: Optional[Indicator]


class Mode(enum.Enum):
    CREATE = enum.auto()
    RECALL = enum.auto()


class Status(NamedTuple):
    mode: Mode
    recall_name: Optional[str]
    navigating: bool
    recallable: bool


class PropertyView(NamedTuple):
    name: str
    value: str
    active: bool
    invalid: bool
    mouse_adjusting: bool
    fine: bool
    typed_display: Optional[str]
    shortcut_letter: Optional[str]
    hint: str
    static: bool
    valueless: bool


class StageView(NamedTuple):
    label: str
    active: bool


def render(
    heading: str, status: Status, stages: list[StageView], properties: list[PropertyView],
    warnings: Optional[list[str]]
) -> list[Line]:
    heading_gap = overlay_config.HEADING_STAGES_GAP if stages else overlay_config.HEADING_GAP

    lines = [
        status_line(status),
        heading_line(heading.upper(), heading_gap),
    ]

    if stages:
        lines.append(stages_line(stages))

    for view in properties:
        color = property_color(view)
        alpha = property_alpha(view, status.navigating)
        indicator = property_indicator(view, status.navigating)

        lines.append(property_line(property_text(view), color, alpha, indicator))
        lines.append(hint_line(property_hint(view), color, alpha))

    # `None` means the operator does not run any audits. An empty list
    # means every audit passed, and the block is still drawn to show that.
    if warnings is not None:
        list_color = theme_color(theme_config.NEUTRAL)
        label_color = theme_color(theme_config.ALERT) if warnings else list_color

        warnings_active = warnings and not status.navigating
        alpha = theme_config.ALPHA_FULL if warnings_active else theme_config.ALPHA_FILL

        # Each line holds the gap below it, so the gap above the warnings is added to the line before them.
        lines[-1] = with_gap_below(lines[-1], overlay_config.WARNINGS_TOP_GAP)

        lines.append(warnings_label_line(warnings_label(warnings), label_color, alpha))
        lines.append(warnings_list_line(warnings_text(warnings), list_color, alpha))

    return lines


def status_segments(status: Status) -> list[Segment]:
    in_recall = status.mode == Mode.RECALL
    recall_label = overlay_config.STATUS_LABEL_RECALL

    if not status.recallable:
        return [Segment(overlay_config.STATUS_LABEL_CREATE, theme_config.ALPHA_FULL)]

    if in_recall and status.recall_name is not None:
        recall_label = f"{overlay_config.STATUS_LABEL_RECALL} ({status.recall_name.upper()})"

    active = theme_config.ALPHA_FULL
    inactive = theme_config.ALPHA_DIM

    return [
        Segment(overlay_config.STATUS_LABEL_CREATE, inactive if in_recall else active),
        Segment(overlay_config.STATUS_SEPARATOR, inactive),
        Segment(recall_label, active if in_recall else inactive),
    ]


def stage_segments(stages: list[StageView]) -> list[Segment]:
    segments = []

    for number, stage in enumerate(stages, start=1):
        if segments:
            segments.append(Segment(
                overlay_config.STAGES_SEPARATOR, theme_config.ALPHA_DIM))

        text = overlay_config.STAGE_FORMAT.format(number=number, label=stage.label.upper())
        alpha = theme_config.ALPHA_FULL if stage.active else theme_config.ALPHA_DIM

        segments.append(Segment(text, alpha))

    return segments


def property_color(view: PropertyView) -> tuple[float, ...]:
    if view.static:
        return theme_color(theme_config.STATIC)

    if view.typed_display is not None:
        if view.invalid:
            return theme_color(theme_config.ALERT)

        return theme_color(theme_config.INPUT)

    if view.active and view.mouse_adjusting:
        return theme_color(theme_config.LIVE)

    return theme_color(theme_config.NEUTRAL)


def property_alpha(view: PropertyView, navigating: bool) -> float:
    if view.static:
        return theme_config.ALPHA_FULL

    if navigating:
        return theme_config.ALPHA_DIM

    return theme_config.ALPHA_FULL if view.active else theme_config.ALPHA_DIM


def property_text(view: PropertyView) -> str:
    if view.valueless:
        return view.name

    typing = view.typed_display is not None and view.active
    suffix = f" ({view.typed_display})" if typing else ""

    return f"{view.name}: {view.value}{suffix}"


def property_hint(view: PropertyView) -> str:
    if view.shortcut_letter is None:
        return view.hint

    prefix = f"Shortcut: {view.shortcut_letter}"

    if not view.hint:
        return prefix

    return f"{prefix}{overlay_config.PROPERTY_HINT_SHORTCUT_SEPARATOR}{view.hint}"


def property_indicator(view: PropertyView, navigating: bool) -> Optional[Indicator]:
    if navigating or not view.active:
        return None

    color = property_color(view)

    if view.typed_display is not None or not view.mouse_adjusting:
        glyph = overlay_config.DOT_FINE if view.fine else overlay_config.DOT_COARSE

        return dot_indicator(glyph, color)

    glyph = overlay_config.CHEVRON_FINE if view.fine else overlay_config.CHEVRON_COARSE

    return chevron_indicator(glyph, color)


def warnings_label(issues: list[str]) -> str:
    if not issues:
        return overlay_config.WARNINGS_LABEL

    return overlay_config.WARNINGS_LABEL_FORMAT.format(count=len(issues))


def warnings_text(issues: list[str]) -> str:
    if not issues:
        return overlay_config.WARNINGS_EMPTY

    return overlay_config.WARNINGS_SEPARATOR.join(issues)


def status_line(status: Status) -> Line:
    if status.navigating:
        segments = [Segment(overlay_config.STATUS_LABEL_NAVIGATING, theme_config.ALPHA_FULL)]
        color = theme_color(theme_config.LIVE)
    else:
        segments = status_segments(status)
        color = theme_color(theme_config.ACCENT)

    return Line(
        segments, color, theme_config.ALPHA_FULL,
        theme_config.FONT_SIZE_SMALL,
        theme_config.FONT_SIZE_SMALL + overlay_config.STATUS_GAP,
        None)


def heading_line(text: str, gap: float) -> Line:
    return Line(
        text, theme_color(theme_config.NEUTRAL), theme_config.ALPHA_FULL,
        theme_config.FONT_SIZE_LARGE,
        theme_config.FONT_SIZE_LARGE + gap,
        None)


def stages_line(stages: list[StageView]) -> Line:
    return Line(
        stage_segments(stages), theme_color(theme_config.NEUTRAL), theme_config.ALPHA_FULL,
        theme_config.FONT_SIZE_SMALL,
        theme_config.FONT_SIZE_SMALL + overlay_config.STAGES_GAP,
        None)


def property_line(
    text: str, color: tuple[float, ...], alpha: float, indicator: Optional[Indicator]
) -> Line:
    return Line(
        text, color, alpha,
        theme_config.FONT_SIZE_REGULAR,
        theme_config.FONT_SIZE_REGULAR + overlay_config.PROPERTY_GAP,
        indicator)


def hint_line(text: str, color: tuple[float, ...], alpha: float) -> Line:
    return Line(
        text, color, alpha * theme_config.ALPHA_HINT,
        theme_config.FONT_SIZE_SMALL,
        theme_config.FONT_SIZE_SMALL + overlay_config.PROPERTY_HINT_GAP,
        None)


def warnings_label_line(text: str, color: tuple[float, ...], alpha: float) -> Line:
    return Line(
        text, color, alpha,
        theme_config.FONT_SIZE_REGULAR,
        theme_config.FONT_SIZE_REGULAR + overlay_config.WARNINGS_LABEL_GAP,
        None)


def warnings_list_line(text: str, color: tuple[float, ...], alpha: float) -> Line:
    return Line(
        text, color, alpha,
        theme_config.FONT_SIZE_SMALL,
        theme_config.FONT_SIZE_SMALL + overlay_config.WARNINGS_LIST_GAP,
        None)


def with_gap_below(line: Line, gap: float) -> Line:
    return line._replace(height=line.height + gap)


def dot_indicator(glyph: str, color: tuple[float, ...]) -> Indicator:
    return Indicator(
        glyph, color,
        overlay_config.DOT_FONT_SIZE, overlay_config.DOT_GAP,
        overlay_config.DOT_X_OFFSET, overlay_config.DOT_Y_OFFSET)


def chevron_indicator(glyph: str, color: tuple[float, ...]) -> Indicator:
    return Indicator(
        glyph, color,
        overlay_config.CHEVRON_FONT_SIZE, overlay_config.CHEVRON_GAP,
        overlay_config.CHEVRON_X_OFFSET, overlay_config.CHEVRON_Y_OFFSET)


def scale_factor() -> float:
    scale = overlay_setting(overlay_config.SCALE)

    preferences = bpy.context.preferences
    assert preferences is not None

    return preferences.system.pixel_size * scale


def toolbar_width(area: Area) -> int:
    for region in area.regions:
        if region.type == "TOOLS":
            return region.width

    return 0


def line_width(line: Line, scale: float) -> float:
    blf.size(overlay_config.FONT_ID, line.size * scale)

    if isinstance(line.text, list):
        return sum(
            blf.dimensions(overlay_config.FONT_ID, segment.text)[0]
            for segment in line.text)

    return blf.dimensions(overlay_config.FONT_ID, line.text)[0]


def content_width(lines: list[Line], scale: float) -> float:
    return max((line_width(line, scale) for line in lines), default=0)


def draw_background(
    area: Area, left: float, cursor: float, total_height: float, width: float, scale: float
) -> None:
    # Indicators appear and disappear beside the text, so the left edge is a fixed distance from the toolbar
    # instead of following the indicators. This keeps the background from resizing every time an indicator changes.
    x0 = toolbar_width(area) + overlay_config.BACKGROUND_LEFT_INSET * scale
    x1 = left + width + overlay_config.BACKGROUND_PADDING_RIGHT * scale
    y0 = cursor - total_height - overlay_config.BACKGROUND_PADDING_BOTTOM * scale
    y1 = cursor + overlay_config.BACKGROUND_PADDING_TOP * scale

    draw_rounded_rect(
        x0, y0, x1, y1,
        overlay_config.BACKGROUND_CORNER_RADIUS * scale,
        theme_color(theme_config.BACKDROP),
        overlay_setting(overlay_config.BACKGROUND_OPACITY))


def draw(area: Area, region: Region, lines: list[Line]) -> None:
    scale = scale_factor()

    # The toolbar covers the left side of the `WINDOW` region, so the text starts after
    # the toolbar's width. `LEFT_OFFSET` is the gap from the toolbar's inner edge.
    left = toolbar_width(area) + overlay_config.LEFT_OFFSET * scale

    total_height = sum(line.height * scale for line in lines)
    cursor = region.height / 2 + total_height / 2

    draw_background(area, left, cursor, total_height, content_width(lines, scale), scale)

    for line in lines:
        baseline = cursor - line.size * scale

        if isinstance(line.text, list):
            draw_segments(left, baseline, line.color, line.size * scale, line.text)
        else:
            if line.indicator is not None:
                draw_indicator(left, baseline, line.indicator, scale)

            draw_text(left, baseline, line.text, line.size * scale, line.color, line.alpha)

        cursor -= line.height * scale


def _font_color(color: tuple[float, ...], alpha: float) -> None:
    blf.color(overlay_config.FONT_ID, color[0], color[1], color[2], alpha)


def draw_text(
    x: float, baseline: float, text: str, size: float, color: tuple[float, ...], alpha: float
) -> None:
    blf.size(overlay_config.FONT_ID, size)
    _font_color(color, alpha)
    blf.position(overlay_config.FONT_ID, x, baseline, 0)
    blf.draw(overlay_config.FONT_ID, text)


def draw_segments(
    left: float, baseline: float, color: tuple[float, ...], size: float,
    segments: list[Segment]
) -> None:
    blf.size(overlay_config.FONT_ID, size)
    cursor_x = left

    for segment in segments:
        _font_color(color, segment.alpha)
        blf.position(overlay_config.FONT_ID, cursor_x, baseline, 0)
        blf.draw(overlay_config.FONT_ID, segment.text)
        cursor_x += blf.dimensions(overlay_config.FONT_ID, segment.text)[0]


def draw_indicator(
    left: float, property_baseline: float, indicator: Indicator, scale: float
) -> None:
    blf.size(overlay_config.FONT_ID, indicator.size * scale)
    glyph_width, _ = blf.dimensions(overlay_config.FONT_ID, indicator.glyph)

    x = left - glyph_width - indicator.gap * scale + indicator.x_offset * scale
    y = property_baseline + indicator.y_offset * scale

    _font_color(indicator.color, theme_config.ALPHA_FULL)
    blf.position(overlay_config.FONT_ID, x, y, 0)
    blf.draw(overlay_config.FONT_ID, indicator.glyph)
