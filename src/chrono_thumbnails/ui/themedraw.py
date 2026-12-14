"""The program draws the parts of its windows whose colours Fusion would work out itself (D-036).

Fusion draws buttons, fields, frames, headers, scroll bars, number boxes, dropdowns, sliders and tick boxes with colours it makes
from the palette: shades a little lighter or darker, outlines, gradients. Those colours were Fusion's, not the program's. Here every
such part is drawn with a colour of the theme table (themes.py) and nothing else; Fusion still places the parts and draws the words.
Every part is drawn at its real size, so its lines fall on whole pixels at every UI scaling."""

from typing import cast

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (QAbstractSpinBox, QStyle, QStyleOption, QStyleOptionButton, QStyleOptionComboBox, QStyleOptionComplex,
                               QStyleOptionFrame, QStyleOptionHeader, QStyleOptionProgressBar, QStyleOptionSlider, QStyleOptionSpinBox,
                               QStyleOptionTab, QTabBar, QWidget)

from chrono_thumbnails.ui.programscale import scaled_size
from chrono_thumbnails.ui.themes import colour

# --- Version ------------------------------------------------------------
__version__ = "themedraw.py 3.1.161"

# --- Version history ----------------------------------------------------
# v3.1.161: A scroll bar without arrows and border, its ends rounded by 4 pixels, scaled (application requirements 2.6)
# v3.1.160: A scroll bar's handle 2 pixels from its sides, scaled, and none from its ends (application requirements 4)
# v3.1.155: As Chrono Disk Map: tick marks 3 pixels long, the first and last 4 from the slider's top; the groove through the handle's middle; a
#           group's frame rounded by 4 pixels (the owner)
# v3.1.153: A slider's tick marks under the middle of the handle at their value, as Fusion places them (the owner)
# v3.1.152: A slider's tick marks through the middle of their pixels, one sharp pixel wide (the owner)
# v3.0.140: Initial: buttons, fields, frames, headers, scroll bars, number boxes, dropdowns, sliders and tick boxes in the theme's colours (D-036)

RADIUS_PX: float = 3.0  # the rounding of buttons, fields and frames, at 100 %
ARROW_PX: float = 4.0  # half the width of a small arrow, at 100 %
GROOVE_PX: float = 4.0  # the thickness of a slider's groove, at 100 %
TICK_PX: float = 3.0  # the length of a slider's tick mark, at 100 % (as Chrono Disk Map)
END_TICK_PX: float = 4.0  # the first and the last tick mark are a pixel longer, upwards, as Fusion draws them (as Chrono Disk Map); they
# start at the slider's top, the others end where they end
GROUP_RADIUS_PX: float = 4.0  # the rounding of a group's frame, at 100 % (as Chrono Disk Map)
SCROLLBAR_SIDE_PX = 2  # between a scroll bar's handle and its sides, at 100 %; none at its ends
SCROLLBAR_END_RADIUS_PX: float = 4.0  # the rounding of a scroll bar's end corners, at 100 % (application requirements 2.6)
HANDLE_RADIUS_PX: float = 4.0  # a slider handle's rounding, at 100 % (as Chrono Disk Map)
State = QStyle.StateFlag
PE = QStyle.PrimitiveElement
CE = QStyle.ControlElement
CC = QStyle.ComplexControl
SC = QStyle.SubControl


def _field[T](option: QStyleOption, name: str, kind: type[T]) -> T:
    """A field of a style option: the stub of QStyleOption gives its fields no type."""
    del kind
    return cast(T, getattr(option, name))


def _rect(option: QStyleOption) -> QRect:
    return QRect(_field(option, "rect", QRect))


def _state(option: QStyleOption) -> QStyle.StateFlag:
    return _field(option, "state", QStyle.StateFlag)


def _on(option: QStyleOption, flag: QStyle.StateFlag) -> bool:
    return bool(_state(option) & flag)


def _radius() -> float:
    return float(scaled_size(RADIUS_PX))


def _inside(rect: QRect) -> QRectF:
    """The rectangle a one-pixel line is drawn on, so the line falls on whole pixels."""
    return QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5)


def _box(painter: QPainter, rect: QRect, fill: QBrush | QColor | None, border: QColor | None, radius: float | None = None) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(border, 1) if border is not None else Qt.PenStyle.NoPen)
    painter.setBrush(fill if fill is not None else Qt.BrushStyle.NoBrush)
    corner = _radius() if radius is None else radius
    painter.drawRoundedRect(_inside(rect), corner, corner)
    painter.restore()


def _arrow(painter: QPainter, rect: QRect, direction: Qt.ArrowType, enabled: bool) -> None:
    """A small filled arrow in the middle of a place."""
    if not rect.isValid():
        return
    half = float(scaled_size(ARROW_PX))
    centre = QRectF(rect).center()
    x, y, tip = centre.x(), centre.y(), half / 2
    points = {Qt.ArrowType.UpArrow: [(x - half, y + tip), (x + half, y + tip), (x, y - tip)],
              Qt.ArrowType.DownArrow: [(x - half, y - tip), (x + half, y - tip), (x, y + tip)],
              Qt.ArrowType.LeftArrow: [(x + tip, y - half), (x + tip, y + half), (x - tip, y)],
              Qt.ArrowType.RightArrow: [(x - tip, y - half), (x - tip, y + half), (x + tip, y)]}.get(direction, [])
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(colour("button_text" if enabled else "disabled_text"))
    painter.drawPolygon(QPolygonF([QPointF(px, py) for px, py in points]))
    painter.restore()


def _button_fill(rect: QRect, pressed: bool) -> QBrush:
    if pressed:
        return QBrush(colour("button_pressed"))
    gradient = QLinearGradient(QPointF(rect.topLeft()), QPointF(rect.bottomLeft()))
    gradient.setColorAt(0.0, colour("button_top"))
    gradient.setColorAt(1.0, colour("button_bottom"))
    return QBrush(gradient)


def _button_border(option: QStyleOption, default: bool = False) -> QColor:
    enabled = _on(option, State.State_Enabled)
    lit = _on(option, State.State_MouseOver) or _on(option, State.State_HasFocus) or default
    return colour("focus" if enabled and lit else "button_border")


def draw_button(option: QStyleOption, painter: QPainter) -> None:
    rect = _rect(option)
    pressed = _on(option, State.State_Sunken) or _on(option, State.State_On)
    default = isinstance(option, QStyleOptionButton) and bool(
        _field(option, "features", QStyleOptionButton.ButtonFeature) & QStyleOptionButton.ButtonFeature.DefaultButton)
    _box(painter, rect, _button_fill(rect, pressed), _button_border(option, default))


def _draw_tool_button(option: QStyleOption, painter: QPainter) -> None:
    raised_only_on_hover = _on(option, State.State_AutoRaise)
    active = _on(option, State.State_MouseOver) or _on(option, State.State_Sunken) or _on(option, State.State_On)
    if raised_only_on_hover and not (active and _on(option, State.State_Enabled)):
        return
    draw_button(option, painter)


def _field_border(option: QStyleOption) -> QColor:
    enabled = _on(option, State.State_Enabled)
    return colour("focus" if enabled and _on(option, State.State_HasFocus) else "field_border")


def _draw_field(option: QStyleOption, painter: QPainter) -> None:
    line_width = _field(option, "lineWidth", int) if isinstance(option, QStyleOptionFrame) else 1
    _box(painter, _rect(option), colour("base"), _field_border(option) if line_width > 0 else None)


def _draw_check(option: QStyleOption, painter: QPainter) -> None:
    rect = _rect(option)
    enabled = _on(option, State.State_Enabled)
    lit = enabled and _on(option, State.State_MouseOver)
    _box(painter, rect, colour("indicator_fill" if enabled else "window"), colour("focus" if lit else "indicator_border"),
         float(scaled_size(2)))
    mark = colour("indicator_mark" if enabled else "disabled_text")
    inner = QRectF(rect).adjusted(rect.width() * 0.22, rect.height() * 0.22, -rect.width() * 0.22, -rect.height() * 0.22)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if _on(option, State.State_NoChange):
        painter.fillRect(QRectF(inner.left(), inner.center().y() - rect.height() * 0.08, inner.width(), rect.height() * 0.16), mark)
    elif _on(option, State.State_On):
        pen = QPen(mark, max(1.5, rect.width() / 7.0))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        path = QPainterPath(QPointF(inner.left(), inner.center().y()))
        path.lineTo(QPointF(inner.left() + inner.width() * 0.38, inner.bottom()))
        path.lineTo(QPointF(inner.right(), inner.top()))
        painter.drawPath(path)
    painter.restore()


def _draw_radio(option: QStyleOption, painter: QPainter) -> None:
    rect = _rect(option)
    enabled = _on(option, State.State_Enabled)
    lit = enabled and _on(option, State.State_MouseOver)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(colour("focus" if lit else "indicator_border"), 1))
    painter.setBrush(colour("indicator_fill" if enabled else "window"))
    painter.drawEllipse(_inside(rect))
    if _on(option, State.State_On):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour("indicator_mark" if enabled else "disabled_text"))
        dot = QRectF(rect).adjusted(rect.width() * 0.27, rect.height() * 0.27, -rect.width() * 0.27, -rect.height() * 0.27)
        painter.drawEllipse(dot)
    painter.restore()


def _draw_focus(option: QStyleOption, painter: QPainter) -> None:
    painter.save()
    painter.setPen(QPen(colour("focus"), 1))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRect(_inside(_rect(option)))
    painter.restore()


def draw_own_primitive(element: QStyle.PrimitiveElement, option: QStyleOption, painter: QPainter) -> bool:
    """Draws the part when the program draws it itself, and says whether it did."""
    if element in (PE.PE_PanelButtonCommand, PE.PE_PanelButtonBevel):
        draw_button(option, painter)
    elif element == PE.PE_PanelButtonTool:
        _draw_tool_button(option, painter)
    elif element == PE.PE_PanelLineEdit:
        _draw_field(option, painter)
    elif element == PE.PE_FrameLineEdit:
        _box(painter, _rect(option), None, _field_border(option))
    elif element == PE.PE_Frame:
        _box(painter, _rect(option), None, colour("view_border"), 0.0)
    elif element == PE.PE_FrameGroupBox:
        _box(painter, _rect(option), None, colour("frame"), float(scaled_size(GROUP_RADIUS_PX)))
    elif element == PE.PE_FrameTabWidget:
        _box(painter, _rect(option), None, colour("frame"))
    elif element == PE.PE_PanelMenu:
        _box(painter, _rect(option), colour("menu_base"), colour("frame"), 0.0)
    elif element == PE.PE_FrameMenu:
        _box(painter, _rect(option), None, colour("frame"), 0.0)
    elif element == PE.PE_PanelTipLabel:
        _box(painter, _rect(option), colour("tooltip_base"), colour("frame"), 0.0)
    elif element in (PE.PE_IndicatorCheckBox, PE.PE_IndicatorItemViewItemCheck):
        _draw_check(option, painter)
    elif element == PE.PE_IndicatorRadioButton:
        _draw_radio(option, painter)
    elif element == PE.PE_FrameFocusRect:
        _draw_focus(option, painter)
    else:
        return False
    return True


def _draw_header(option: QStyleOption, painter: QPainter) -> None:
    rect = _rect(option)
    gradient = QLinearGradient(QPointF(rect.topLeft()), QPointF(rect.bottomLeft()))
    gradient.setColorAt(0.0, colour("header_top"))
    gradient.setColorAt(1.0, colour("header_bottom"))
    painter.fillRect(rect, QBrush(gradient))
    painter.save()
    painter.setPen(QPen(colour("header_border"), 1))
    painter.drawLine(rect.bottomLeft(), rect.bottomRight())
    if isinstance(option, QStyleOptionHeader) and _field(option, "orientation", Qt.Orientation) == Qt.Orientation.Horizontal:
        painter.drawLine(rect.right(), rect.top() + scaled_size(3), rect.right(), rect.bottom() - scaled_size(3))
    painter.restore()


def _draw_progress_contents(option: QStyleOption, painter: QPainter) -> bool:
    if not isinstance(option, QStyleOptionProgressBar):
        return False
    least, most, now = _field(option, "minimum", int), _field(option, "maximum", int), _field(option, "progress", int)
    if most <= least:
        return False  # a bar that only says it is busy: Fusion moves it, in the theme's highlight
    rect = _rect(option)
    share = max(0.0, min(1.0, (now - least) / (most - least)))
    done = QRect(rect)
    done.setWidth(round(rect.width() * share))
    if done.width() > 0:
        _box(painter, done, colour("highlight"), None)
    return True


def _draw_tab(option: QStyleOption, painter: QPainter) -> bool:
    if not isinstance(option, QStyleOptionTab) or _field(option, "shape", QTabBar.Shape) != QTabBar.Shape.RoundedNorth:
        return False
    rect = _rect(option)
    chosen = _on(option, State.State_Selected)
    if not chosen:
        rect.setTop(rect.top() + scaled_size(2))
    fill = colour("window") if chosen else colour("button_bottom")
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(colour("focus" if chosen else "frame"), 1))
    painter.setBrush(fill)
    shape = _inside(rect).adjusted(0, 0, 0, _radius())
    painter.setClipRect(rect)
    painter.drawRoundedRect(shape, _radius(), _radius())
    painter.restore()
    return True


def _draw_splitter(option: QStyleOption, painter: QPainter) -> None:
    rect = _rect(option)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(colour("frame"))
    dot = float(scaled_size(2))
    centre = QRectF(rect).center()
    upright = rect.height() > rect.width()
    for step in (-1, 0, 1):
        offset = step * dot * 2.5
        place = QPointF(centre.x(), centre.y() + offset) if upright else QPointF(centre.x() + offset, centre.y())
        painter.drawEllipse(place, dot / 2, dot / 2)
    painter.restore()


def draw_own_control(element: QStyle.ControlElement, option: QStyleOption, painter: QPainter) -> bool:
    """Draws the control when the program draws it itself, and says whether it did."""
    if element in (CE.CE_HeaderSection, CE.CE_HeaderEmptyArea):
        _draw_header(option, painter)
    elif element == CE.CE_ProgressBarGroove:
        _box(painter, _rect(option), colour("base"), colour("view_border"))
    elif element == CE.CE_ProgressBarContents:
        return _draw_progress_contents(option, painter)
    elif element == CE.CE_TabBarTabShape:
        return _draw_tab(option, painter)
    elif element == CE.CE_Splitter:
        _draw_splitter(option, painter)
    else:
        return False
    return True


def _part_rect(style: QStyle, control: QStyle.ComplexControl, option: QStyleOptionComplex, part: QStyle.SubControl,
               widget: QWidget | None) -> QRect:
    return style.subControlRect(control, option, part, cast(QWidget, widget))


def _active(option: QStyleOptionComplex, part: QStyle.SubControl) -> bool:
    return bool(_field(option, "activeSubControls", QStyle.SubControl) & part)


def _draw_scroll_bar(style: QStyle, option: QStyleOptionSlider, painter: QPainter, widget: QWidget | None) -> None:
    painter.save()  # no border, its end corners rounded (application requirements 2.6)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(colour("scrollbar_groove"))
    corner = float(scaled_size(SCROLLBAR_END_RADIUS_PX))
    painter.drawRoundedRect(QRectF(_rect(option)), corner, corner)
    painter.restore()
    enabled = _on(option, State.State_Enabled)
    handle = _part_rect(style, CC.CC_ScrollBar, option, SC.SC_ScrollBarSlider, widget)
    horizontal = _field(option, "orientation", Qt.Orientation) == Qt.Orientation.Horizontal
    if handle.isValid() and enabled:
        lit = _active(option, SC.SC_ScrollBarSlider) and (_on(option, State.State_MouseOver) or _on(option, State.State_Sunken))
        side = scaled_size(SCROLLBAR_SIDE_PX)  # on the sides only, none at the ends (application requirements 2.6)
        across = handle.adjusted(0, side, 0, -side) if horizontal else handle.adjusted(side, 0, -side, 0)
        _box(painter, across, colour("scrollbar_handle_hover" if lit else "scrollbar_handle"), None,
             min(across.width(), across.height()) / 2.0)  # the pill form


def _draw_spin_box(style: QStyle, option: QStyleOptionSpinBox, painter: QPainter, widget: QWidget | None) -> None:
    rect = _rect(option)
    enabled = _on(option, State.State_Enabled)
    if _field(option, "frame", bool):
        _box(painter, rect, colour("base" if enabled else "window"), _field_border(option))
    if _field(option, "buttonSymbols", QAbstractSpinBox.ButtonSymbols) == QAbstractSpinBox.ButtonSymbols.NoButtons:
        return
    up = _part_rect(style, CC.CC_SpinBox, option, SC.SC_SpinBoxUp, widget)
    down = _part_rect(style, CC.CC_SpinBox, option, SC.SC_SpinBoxDown, widget)
    steps = _field(option, "stepEnabled", QAbstractSpinBox.StepEnabledFlag)
    painter.save()
    painter.setPen(QPen(colour("field_border"), 1))
    left = min(up.left(), down.left())
    painter.drawLine(left, rect.top() + 2, left, rect.bottom() - 2)
    painter.restore()
    for place, flag, direction, part in ((up, QAbstractSpinBox.StepEnabledFlag.StepUpEnabled, Qt.ArrowType.UpArrow, SC.SC_SpinBoxUp),
                                         (down, QAbstractSpinBox.StepEnabledFlag.StepDownEnabled, Qt.ArrowType.DownArrow,
                                          SC.SC_SpinBoxDown)):
        if _active(option, part) and _on(option, State.State_Sunken):
            painter.fillRect(place, colour("button_pressed"))
        _arrow(painter, place, direction, enabled and bool(steps & flag))


def _draw_combo_box(style: QStyle, option: QStyleOptionComboBox, painter: QPainter, widget: QWidget | None) -> None:
    rect = _rect(option)
    enabled = _on(option, State.State_Enabled)
    framed = _field(option, "frame", bool)
    if _field(option, "editable", bool):
        _box(painter, rect, colour("base" if enabled else "window"), _field_border(option) if framed else None)
    else:
        pressed = _on(option, State.State_Sunken) or _on(option, State.State_On)
        _box(painter, rect, _button_fill(rect, pressed), _button_border(option) if framed else None)
    _arrow(painter, _part_rect(style, CC.CC_ComboBox, option, SC.SC_ComboBoxArrow, widget), Qt.ArrowType.DownArrow, enabled)


def _draw_slider(style: QStyle, option: QStyleOptionSlider, painter: QPainter, widget: QWidget | None) -> None:
    enabled = _on(option, State.State_Enabled)
    groove = _part_rect(style, CC.CC_Slider, option, SC.SC_SliderGroove, widget)
    handle = _part_rect(style, CC.CC_Slider, option, SC.SC_SliderHandle, widget)
    horizontal = _field(option, "orientation", Qt.Orientation) == Qt.Orientation.Horizontal
    thick = float(scaled_size(GROOVE_PX))
    centre = QRectF(handle).center() if horizontal else QRectF(groove).center()  # the groove through the handle's middle
    if horizontal:
        bar = QRectF(groove.left(), centre.y() - thick / 2, groove.width(), thick)
        done = QRectF(bar.left(), bar.top(), QRectF(handle).center().x() - bar.left(), thick)
    else:
        bar = QRectF(centre.x() - thick / 2, groove.top(), thick, groove.height())
        done = QRectF(bar.left(), QRectF(handle).center().y(), thick, bar.bottom() - QRectF(handle).center().y())
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(colour("slider_groove"))
    painter.drawRoundedRect(bar, thick / 2, thick / 2)
    painter.setBrush(colour("highlight" if enabled else "disabled_text"))
    painter.drawRoundedRect(done, thick / 2, thick / 2)
    _draw_ticks(style, option, painter, widget, horizontal)
    lit = enabled and _active(option, SC.SC_SliderHandle) and _on(option, State.State_Sunken)  # while it is held down
    painter.restore()
    # a box with straight sides on whole pixels, as Fusion placed it: a round knob's edge moved with the UI scaling (D-031)
    _box(painter, handle, _button_fill(handle, False) if enabled else QBrush(colour("window")),
         colour("focus" if lit else "button_border"), float(scaled_size(HANDLE_RADIUS_PX)))


def _draw_ticks(style: QStyle, option: QStyleOptionSlider, painter: QPainter, widget: QWidget | None, horizontal: bool) -> None:
    """A mark for every interval, each under the middle of the handle as it stands at that value, as Fusion places them (the owner,
    3.1.153), and through the middle of a pixel: one sharp pixel wide, never half of two (3.1.152)."""
    where = _field(option, "tickPosition", int)
    interval = _field(option, "tickInterval", int) or _field(option, "pageStep", int)
    least, most = _field(option, "minimum", int), _field(option, "maximum", int)
    if not where or interval <= 0 or most <= least:
        return
    rect = _rect(option)
    length = scaled_size(TICK_PX)
    pen = QPen(colour("frame"), 1)
    pen.setCapStyle(Qt.PenCapStyle.FlatCap)  # exactly as long as the mark, never half a pixel past its ends
    painter.setPen(pen)
    at_value = QStyleOptionSlider(option)
    value = least
    long_length = scaled_size(END_TICK_PX)
    while value <= most:
        setattr(at_value, "sliderPosition", value)
        at_an_end = value in (least, most)
        start = 0 if at_an_end else long_length - length  # every mark ends on the same row
        mark = long_length if at_an_end else length
        handle = _part_rect(style, CC.CC_Slider, at_value, SC.SC_SliderHandle, widget)
        if horizontal:
            x = handle.left() + handle.width() // 2 + 0.5
            painter.drawLine(QPointF(x, rect.top() + start), QPointF(x, rect.top() + start + mark))
        else:
            y = handle.top() + handle.height() // 2 + 0.5
            painter.drawLine(QPointF(rect.left() + start, y), QPointF(rect.left() + start + mark, y))
        value += interval


def draw_own_complex(style: QStyle, control: QStyle.ComplexControl, option: QStyleOptionComplex, painter: QPainter,
                     widget: QWidget | None) -> bool:
    """Draws the complex control when the program draws it itself, and says whether it did."""
    if control == CC.CC_ScrollBar and isinstance(option, QStyleOptionSlider):
        _draw_scroll_bar(style, option, painter, widget)
    elif control == CC.CC_SpinBox and isinstance(option, QStyleOptionSpinBox):
        _draw_spin_box(style, option, painter, widget)
    elif control == CC.CC_ComboBox and isinstance(option, QStyleOptionComboBox):
        _draw_combo_box(style, option, painter, widget)
    elif control == CC.CC_Slider and isinstance(option, QStyleOptionSlider):
        _draw_slider(style, option, painter, widget)
    else:
        return False
    return True
