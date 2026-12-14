"""The program's style (D-031), translated from Chrono IP Scanner's scaled_style.cpp (1.4.128).

UI scaling scales everything, not only the words: the circles and boxes, the padding of buttons and dropdowns, the slider, the scroll
bars, the spacing and the margins are all as large as the scale in use says. A layer over Qt's Fusion style, so whatever fits at 100 %
fits at every scale. It asks the scale in use each time, so a change takes effect at once. It also carries the program's own outlines
of tick boxes and round buttons and its own button icons (D-030)."""
import sys
from typing import cast, override

from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QPointF, QRect, QRectF, QSize, QSizeF
from PySide6.QtGui import QFont, QFontInfo, QFontMetrics, QIcon, QImage, QPainter
from PySide6.QtWidgets import (QApplication, QProxyStyle, QSizePolicy, QStyle, QStyleFactory, QStyleHintReturn, QStyleOption,
                               QStyleOptionButton, QStyleOptionComboBox, QStyleOptionComplex, QStyleOptionSlider, QStyleOptionTab,
                               QStyleOptionTabWidgetFrame, QStyleOptionToolButton, QToolBar, QToolButton, QWidget)
from PySide6.QtCore import Qt

from chrono_thumbnails.ui.colours import OWN_ICONS, own_icon
from chrono_thumbnails.ui.exactfont import exact_font, exact_pixel_size
from chrono_thumbnails.ui.themedraw import draw_own_complex, draw_own_control, draw_own_primitive
from chrono_thumbnails.ui.themeicons import theme_icon
from chrono_thumbnails.ui.programscale import is_measuring_at_full_size, program_scale, scaled_size, set_measuring_at_full_size

# --- Version ------------------------------------------------------------
__version__ = "scaledstyle.py 3.1.161"

# --- Version history ----------------------------------------------------
# v3.1.161: A scroll bar has no arrows: its handle runs its whole length (application requirements 2.6)
# v3.1.155: A Settings group: its heading, 6 pixels, then its frame, its contents inside the outline; a slider 19 pixels high, from
#           its longest tick mark to the bottom of its handle (application requirements 4.3, the owner)
# v3.1.152: A slider is as thick as its handle reaches, so its last row of pixels is never cut off (the owner)
# v3.0.140: Buttons, fields, frames, lists, scroll bars and tick boxes drawn in the theme's colours; every icon the program's own (D-036)
# v3.0.132: A comment says how many scaled screens there can be (D-034)
# v2.0.119: Every part drawn at its real size, with Fusion's own sizes scaled through the dots per inch, so lines fall on whole pixels
# v2.0.118: Initial release, translated from Chrono IP Scanner's scaled_style.cpp, with the own outlines and icons of D-030 (D-031)

LEAST_LINE_HEIGHT: int = 14  # the least height Qt gives the line of words in a dropdown or a field
ROUNDED_PARTS: int = 3  # how many parts of a tab are rounded: its ends, its icon and its button
MOST_HANDLE_STEPS: int = 4  # a slider grows to its handle in a turn or two; the handle never moves with the size more often than this
ICON_GAP: int = 4  # Qt's own gap between the icon and the word of a tool button, in real pixels at every scale


class _ScaledScreen:
    """A drawing surface of 96 dots per inch times the scale, one per scale in use: font metrics measured on it tell Fusion the scale."""

    devices: dict[float, QImage] = {}  # one per scale used; at most 31 (50-200 % in steps of 5)


def _field[T](option: QStyleOption, name: str, kind: type[T]) -> T:
    """A field of a style option: the stub of QStyleOption gives its fields no type."""
    del kind
    return cast(T, getattr(option, name))


HEADED_GROUP = "headed_group"  # the property of a group box that is a Settings group: its heading above its frame
HEADING_TO_FRAME_PX = 6  # between a group's heading and its frame, at 100 % (as Chrono Disk Map)
SLIDER_PX = 19  # the height of a horizontal slider, at 100 %: from the top of its longest tick mark to the bottom of its handle, so
# the gaps around it are measured from what is drawn (application requirements 4.3)
SLIDER_HANDLE_PX = 13  # the height of a slider's handle, at 100 %, standing at the bottom of the slider
SB = QStyle.SubControl
SCROLL_BAR_PARTS = (SB.SC_ScrollBarSlider, SB.SC_ScrollBarSubPage, SB.SC_ScrollBarAddPage)  # in the order a click finds them


def scroll_bar_part(option: QStyleOptionSlider, part: QStyle.SubControl, least_handle: int) -> QRect:
    """Where a scroll bar's part stands: it has no arrows at its ends (application requirements 2.6), so its groove is the whole
    scroll bar and its handle runs along all of it, as long as the page is to the whole, never shorter than least_handle."""
    rect = QRect(_field(option, "rect", QRect))
    horizontal = _field(option, "orientation", Qt.Orientation) == Qt.Orientation.Horizontal
    if part == SB.SC_ScrollBarGroove:
        return rect
    if part not in SCROLL_BAR_PARTS:
        return QRect()  # the arrows, and anything else a scroll bar does not have
    length = rect.width() if horizontal else rect.height()
    least, most = _field(option, "minimum", int), _field(option, "maximum", int)
    page = _field(option, "pageStep", int)
    handle = length
    if most > least:
        handle = min(length, max(least_handle, page * length // (most - least + page) if page > 0 else 0))
    start = QStyle.sliderPositionFromValue(least, most, _field(option, "sliderPosition", int), length - handle,
                                           _field(option, "upsideDown", bool))
    along = {SB.SC_ScrollBarSlider: (start, handle), SB.SC_ScrollBarSubPage: (0, start),
             SB.SC_ScrollBarAddPage: (start + handle, length - start - handle)}[part]
    if horizontal:
        place = QRect(rect.left() + along[0], rect.top(), along[1], rect.height())
        return QStyle.visualRect(_field(option, "direction", Qt.LayoutDirection), rect, place)
    return QRect(rect.left(), rect.top() + along[0], rect.width(), along[1])


def headed_group(box: QWidget) -> QWidget:
    """Makes a group box a Settings group: its heading in the normal font at the top left, 6 pixels below it the frame, and inside the
    frame the contents with the margins of its layout (application requirements 4.2, the owner)."""
    box.setProperty(HEADED_GROUP, True)
    # Qt asks the style where the frame and the contents stand when the box is made and when the style changes; the mark changes the
    # style's answer, so the box is told, as a change of style tells it
    QCoreApplication.sendEvent(box, QEvent(QEvent.Type.StyleChange))
    return box


def _headed_group_part(opt: QStyleOptionComplex, sc: QStyle.SubControl) -> QRect:
    rect = _field(opt, "rect", QRect)
    text = _field(opt, "text", str)
    metrics = _field(opt, "fontMetrics", QFontMetrics)
    heading = metrics.height() if text else 0
    frame = QRect(rect)
    if text:
        frame.setTop(rect.top() + heading + scaled_size(HEADING_TO_FRAME_PX))
    if sc == QStyle.SubControl.SC_GroupBoxLabel:
        return QRect(rect.left(), rect.top(), metrics.horizontalAdvance(text), heading) if text else QRect()
    if sc == QStyle.SubControl.SC_GroupBoxFrame:
        return frame
    if sc == QStyle.SubControl.SC_GroupBoxContents:
        return frame.adjusted(1, 1, -1, -1)  # inside the outline of 1 pixel: the layout's margins are the gap as drawn (4.3 C)
    return QRect()


def _part(widget: QWidget | None) -> QWidget:
    """The part a style is asked about, which may be none: the stub says it is always one."""
    return cast(QWidget, widget)


def scale_factor() -> float:
    return program_scale() / 100.0


def _scaled_rect(rect: QRect, factor: float) -> QRect:
    return QRectF(rect.x() * factor, rect.y() * factor, rect.width() * factor, rect.height() * factor).toAlignedRect()


def _at_full_size_rect(rect: QRect, factor: float) -> QRect:
    return QRectF(rect.x() / factor, rect.y() / factor, rect.width() / factor, rect.height() / factor).toAlignedRect()


def _at_full_size_font(font: QFont, factor: float) -> QFont:
    return exact_font(font, exact_pixel_size(font) / factor)


class AsAtFullSize:
    """The style is asked as though the program stood at 100 %: the option it is given is made the size it would have at 100 % (its
    rectangle, its words and its icons) and every size the style looks up is its own, unscaled. Everything is put back as it was when
    this ends. The option is the caller's own, made for this one call."""

    def __init__(self, option: QStyleOption | None, factor: float, widget: QWidget | None) -> None:
        self.option = option
        self.factor = factor
        self.widget = widget
        self.real = QRect()
        self.at_full_size = QRect()
        self.metrics: QFontMetrics | None = None
        self.sizes_were: dict[str, QSize] = {}

    def _smaller(self, name: str) -> None:
        option = cast(QStyleOption, self.option)
        was = QSize(_field(option, name, QSize))
        self.sizes_were[name] = was
        setattr(option, name, (QSizeF(was) / self.factor).toSize())

    def __enter__(self) -> "AsAtFullSize":
        set_measuring_at_full_size(True)
        option = self.option
        if option is None:
            return self
        self.real = QRect(_field(option, "rect", QRect))
        self.metrics = QFontMetrics(_field(option, "fontMetrics", QFontMetrics))
        setattr(option, "rect", _at_full_size_rect(self.real, self.factor))
        font = self.widget.font() if self.widget is not None else QApplication.font()
        setattr(option, "fontMetrics", QFontMetrics(_at_full_size_font(font, self.factor)))
        self.at_full_size = QRect(_field(option, "rect", QRect))
        if isinstance(option, (QStyleOptionButton, QStyleOptionComboBox, QStyleOptionToolButton)):
            self._smaller("iconSize")
        elif isinstance(option, QStyleOptionTabWidgetFrame):
            # The sizes of the tab bar and the corner widgets the tab widget passes in are already scaled: asked at 100 % they are
            # made 100 % too, or the tab bar's place came back scaled a second time.
            for name in ("tabBarSize", "leftCornerWidgetSize", "rightCornerWidgetSize"):
                self._smaller(name)
        elif isinstance(option, QStyleOptionTab):
            for name in ("iconSize", "leftButtonSize", "rightButtonSize"):
                self._smaller(name)
        return self

    def __exit__(self, *_: object) -> None:
        set_measuring_at_full_size(False)
        option = self.option
        if option is None:
            return
        setattr(option, "rect", self.real)
        if self.metrics is not None:
            setattr(option, "fontMetrics", self.metrics)
        for name, was in self.sizes_were.items():
            setattr(option, name, was)


class DrawnAtRealSize:
    """The style draws the control at its real size, so every line of one pixel falls on one whole pixel at every scale: drawn at 100 %
    into an enlarged painter, a line of one pixel became 1.35 or 1.7 pixels wide and showed as a faint or double line (the owner's
    test of 2.0.118). Fusion works out its own fixed sizes, such as its arrows, from the dots per inch of the option's font metrics;
    those metrics are measured on a surface of 96 dots per inch times the scale, so those sizes follow the scale too. The words keep
    their size: the program's fonts are set in pixels, which no number of dots per inch changes."""

    def __init__(self, option: QStyleOption, factor: float, widget: QWidget | None) -> None:
        self.option = option
        self.factor = factor
        self.widget = widget
        self.metrics: QFontMetrics | None = None

    def __enter__(self) -> "DrawnAtRealSize":
        self.metrics = QFontMetrics(_field(self.option, "fontMetrics", QFontMetrics))
        font = QFont(self.widget.font() if self.widget is not None else QApplication.font())
        if font.pixelSize() <= 0:
            font.setPixelSize(QFontInfo(font).pixelSize())  # in pixels, so the dots per inch leave its size alone
        setattr(self.option, "fontMetrics", QFontMetrics(font, _scaled_screen(self.factor)))
        return self

    def __exit__(self, *_: object) -> None:
        if self.metrics is not None:
            setattr(self.option, "fontMetrics", self.metrics)


def _scaled_screen(factor: float) -> QImage:
    device = _ScaledScreen.devices.get(factor)
    if device is None:
        device = QImage(1, 1, QImage.Format.Format_ARGB32)
        dots_per_metre = round(96 * factor / 0.0254)
        device.setDotsPerMeterX(dots_per_metre)
        device.setDotsPerMeterY(dots_per_metre)
        _ScaledScreen.devices[factor] = device
    return device


# Tick boxes, round buttons and the focus frame are drawn without the scaled dots per inch, as in 2.0.118: Fusion draws their outline
# for a screen of more dots per inch only in part, and the program draws its own outline over them (D-030).
_INDICATORS: frozenset[QStyle.PrimitiveElement] = frozenset({
    QStyle.PrimitiveElement.PE_IndicatorCheckBox, QStyle.PrimitiveElement.PE_IndicatorRadioButton,
    QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck, QStyle.PrimitiveElement.PE_FrameFocusRect})
_INDICATOR_CONTROLS: frozenset[QStyle.ControlElement] = frozenset({  # they pass their option on to the indicator inside them
    QStyle.ControlElement.CE_CheckBox, QStyle.ControlElement.CE_RadioButton, QStyle.ControlElement.CE_ItemViewItem})
_MEASURED_DIRECTLY: frozenset[QStyle.ContentsType] = frozenset({
    QStyle.ContentsType.CT_ItemViewItem, QStyle.ContentsType.CT_Menu, QStyle.ContentsType.CT_MenuItem, QStyle.ContentsType.CT_MenuBar,
    QStyle.ContentsType.CT_MenuBarItem})
_PLACED_DIRECTLY: frozenset[QStyle.SubElement] = frozenset({
    # Where a frame's contents go: asked at 100 % and enlarged, the rounding gave a frame of -1 pixel on the right and below at scales
    # like 105 % and 150 %, so every list and page stood a pixel outside its parent and its last column and row were cut off.
    QStyle.SubElement.SE_ShapedFrameContents, QStyle.SubElement.SE_FrameContents,
    # The tab pane and its page likewise: rounded outward, the pane stood a pixel past the tab widget on the right at scales like 85 %.
    QStyle.SubElement.SE_TabWidgetTabPane, QStyle.SubElement.SE_TabWidgetTabContents,
    QStyle.SubElement.SE_ItemViewItemCheckIndicator, QStyle.SubElement.SE_ItemViewItemDecoration,
    QStyle.SubElement.SE_ItemViewItemText, QStyle.SubElement.SE_ItemViewItemFocusRect})


def _is_toolbar_button(widget: QWidget | None) -> bool:
    """A button of a toolbar's own, not the one that shows what does not fit."""
    return (isinstance(widget, QToolButton) and isinstance(widget.parentWidget(), QToolBar)
            and widget.objectName() != "qt_toolbar_ext_button")


def _centre_beside_icon(tool: QStyleOptionToolButton) -> None:
    """A tool button with its word beside its icon has both together in its middle, not on its left. The style draws them from the
    left edge of the place it is given, so that edge moves right by half the room left over, measured with the real icon, gap and
    font: the right edge stays, so the word keeps all the room it had and is never shortened."""
    icon = _field(tool, "icon", QIcon)
    text = _field(tool, "text", str)
    if _field(tool, "toolButtonStyle", Qt.ToolButtonStyle) != Qt.ToolButtonStyle.ToolButtonTextBesideIcon or icon.isNull() or not text:
        return
    rect = QRect(_field(tool, "rect", QRect))
    content = _field(tool, "iconSize", QSize).width() + ICON_GAP + _field(tool, "fontMetrics", QFontMetrics).horizontalAdvance(text)
    if content < rect.width():
        rect.setLeft(rect.left() + (rect.width() - content) // 2)
        setattr(tool, "rect", rect)


class ScaledStyle(QProxyStyle):
    """Fusion, scaled as a whole by the UI scaling, with the program's own outlines and button icons (D-030, D-031)."""

    def __init__(self, underneath: QStyle | None, platform: str = sys.platform) -> None:
        super().__init__(underneath)
        self.with_icons = platform != "win32"  # on Linux the buttons carry icons, on Windows not (the owner, D-030)

    @override
    def styleHint(self, hint: QStyle.StyleHint, option: QStyleOption | None = None, widget: QWidget | None = None,
                  returnData: QStyleHintReturn | None = None) -> int:
        if hint == QStyle.StyleHint.SH_ComboBox_Popup:
            return 0  # a dropdown's list opens below it, not over it around the chosen item
        if hint == QStyle.StyleHint.SH_DialogButtonBox_ButtonsHaveIcons:
            return int(self.with_icons)
        return super().styleHint(hint, option, widget, returnData)

    @override
    def pixelMetric(self, metric: QStyle.PixelMetric, option: QStyleOption | None = None, widget: QWidget | None = None) -> int:
        # Every metric of a style is a size in pixels, and every one of them is drawn larger or smaller with the program. It is asked
        # unscaled, because the style works out some from others, which would be scaled twice.
        if is_measuring_at_full_size():
            return super().pixelMetric(metric, option, widget)
        set_measuring_at_full_size(True)
        try:
            at_full_size = super().pixelMetric(metric, option, widget)
        finally:
            set_measuring_at_full_size(False)
        return scaled_size(at_full_size)

    @override
    def layoutSpacing(self, control1: QSizePolicy.ControlType, control2: QSizePolicy.ControlType, orientation: Qt.Orientation,
                      option: QStyleOption | None = None, widget: QWidget | None = None) -> int:
        return scaled_size(super().layoutSpacing(control1, control2, orientation, option, widget))

    @override
    def sizeFromContents(self, type: QStyle.ContentsType, option: QStyleOption, size: QSize, widget: QWidget | None = None) -> QSize:  # noqa: A002
        result = self._scaled_size_from_contents(type, option, size, widget)
        if type == QStyle.ContentsType.CT_Slider and isinstance(option, QStyleOptionSlider):
            return self._room_for_the_handle(option, result, widget)
        if type != QStyle.ContentsType.CT_ToolButton or not isinstance(option, QStyleOptionToolButton) or not _is_toolbar_button(widget):
            return result
        # At least a square; the arrow of a button with a menu of its own comes on top of it.
        features = _field(option, "features", QStyleOptionToolButton.ToolButtonFeature)
        has_arrow = bool(features & QStyleOptionToolButton.ToolButtonFeature.MenuButtonPopup)
        arrow = self.pixelMetric(QStyle.PixelMetric.PM_MenuButtonIndicator, option, widget) if has_arrow else 0
        return QSize(max(result.width(), result.height() + arrow), result.height())

    def _room_for_the_handle(self, option: QStyleOptionSlider, size: QSize, widget: QWidget | None) -> QSize:
        """A horizontal slider is 20 pixels high at 100 %, its handle at the bottom (as Chrono Disk Map, the owner, 3.1.155). Any other at
        least as thick as its handle reaches: with tick marks Qt asks for less room than the style puts the handle in, which cut off the
        handle's last row of pixels (the owner, 3.1.152)."""
        horizontal = _field(option, "orientation", Qt.Orientation) == Qt.Orientation.Horizontal
        if horizontal:
            return QSize(size.width(), scaled_size(SLIDER_PX))
        placed = QStyleOptionSlider(option)
        for _step in range(MOST_HANDLE_STEPS):
            setattr(placed, "rect", QRect(QPoint(0, 0), size))
            handle = self.subControlRect(QStyle.ComplexControl.CC_Slider, placed, QStyle.SubControl.SC_SliderHandle, widget)
            reach = handle.bottom() + 1 if horizontal else handle.right() + 1
            have = size.height() if horizontal else size.width()
            if reach <= have:
                break
            size = QSize(size.width(), reach) if horizontal else QSize(reach, size.height())
        return size

    def _scaled_size_from_contents(self, type: QStyle.ContentsType, option: QStyleOption, contents: QSize,  # noqa: A002
                                   widget: QWidget | None) -> QSize:
        # A control is its words (already as large as the program draws them) plus the room the style puts around them, part of it
        # fixed in the style itself. That room is measured at 100 % and scaled as a whole, in both directions.
        if program_scale() == 100 or is_measuring_at_full_size() or type in _MEASURED_DIRECTLY:
            return super().sizeFromContents(type, option, contents, _part(widget))
        # Qt holds the line of words in a dropdown or a field at least 14 pixels high, a height made for 100 %, so that least height is
        # scaled with the words. A number box is a field inside, and its field has already been measured this way.
        inside = QSize(contents)
        if widget is not None and type in (QStyle.ContentsType.CT_ComboBox, QStyle.ContentsType.CT_LineEdit):
            words = widget.fontMetrics().height()
            if words < LEAST_LINE_HEIGHT:
                inside.setHeight(inside.height() - (LEAST_LINE_HEIGHT - max(words, scaled_size(LEAST_LINE_HEIGHT))))
        with AsAtFullSize(option, scale_factor(), widget):
            at_full_size = super().sizeFromContents(type, option, inside, _part(widget))
        if not at_full_size.isValid():
            return at_full_size
        # A side the style makes smaller than its contents is the style's own business and is left as it says.
        around = at_full_size - inside
        if type == QStyle.ContentsType.CT_TabBarTab:  # its text, icon and buttons are placed one after the other at 100 %, each rounded
            around.setWidth(around.width() + scaled_size(ROUNDED_PARTS))
        return QSize(inside.width() + scaled_size(around.width()) if around.width() > 0 else at_full_size.width(),
                     inside.height() + scaled_size(around.height()) if around.height() > 0 else at_full_size.height())

    @override
    def subControlRect(self, cc: QStyle.ComplexControl, opt: QStyleOptionComplex, sc: QStyle.SubControl,
                       widget: QWidget | None = None) -> QRect:
        # Where the style puts the parts of a control (the arrow of a dropdown, the buttons of a number box, the handle of a slider)
        # is asked at 100 % and scaled, so it matches what is drawn.
        if cc == QStyle.ComplexControl.CC_GroupBox and widget is not None and widget.property(HEADED_GROUP) is True:
            return _headed_group_part(opt, sc)
        if cc == QStyle.ComplexControl.CC_ScrollBar and isinstance(opt, QStyleOptionSlider):
            return scroll_bar_part(opt, sc, self.pixelMetric(QStyle.PixelMetric.PM_ScrollBarSliderMin, opt, widget))
        place = self._style_place(cc, opt, sc, widget)
        if (cc == QStyle.ComplexControl.CC_Slider and sc == QStyle.SubControl.SC_SliderHandle and isinstance(opt, QStyleOptionSlider)
                and _field(opt, "orientation", Qt.Orientation) == Qt.Orientation.Horizontal):
            # the handle at the bottom of the slider, the tick marks above it (as Chrono Disk Map)
            bottom = _field(opt, "rect", QRect).top() + scaled_size(SLIDER_PX)
            place = QRect(place.left(), bottom - scaled_size(SLIDER_HANDLE_PX), place.width(), scaled_size(SLIDER_HANDLE_PX))
        return place

    def _style_place(self, cc: QStyle.ComplexControl, opt: QStyleOptionComplex, sc: QStyle.SubControl, widget: QWidget | None) -> QRect:
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size():
            return super().subControlRect(cc, opt, sc, _part(widget))
        with AsAtFullSize(opt, factor, widget):
            at_full_size = super().subControlRect(cc, opt, sc, _part(widget))
        place = _scaled_rect(at_full_size, factor)
        if cc == QStyle.ComplexControl.CC_GroupBox:
            # Scaled and rounded outward, the frame stood a pixel past the group box at scales like 170 %, and its right line was
            # cut off now that it is drawn at its real size (2.0.119): every part of a group box stays inside it.
            place = place.intersected(_field(opt, "rect", QRect))
        return place

    @override
    def subElementRect(self, subElement: QStyle.SubElement, option: QStyleOption, widget: QWidget | None = None) -> QRect:
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size() or subElement in _PLACED_DIRECTLY:
            return super().subElementRect(subElement, option, _part(widget))
        with AsAtFullSize(option, factor, widget):
            at_full_size = super().subElementRect(subElement, option, _part(widget))
        return _scaled_rect(at_full_size, factor)

    @override
    def hitTestComplexControl(self, control: QStyle.ComplexControl, option: QStyleOptionComplex, pos: QPoint,
                              widget: QWidget | None = None) -> QStyle.SubControl:
        if control == QStyle.ComplexControl.CC_ScrollBar and isinstance(option, QStyleOptionSlider):
            # at its real size, where it is drawn: the parts of scroll_bar_part, nothing else
            least = self.pixelMetric(QStyle.PixelMetric.PM_ScrollBarSliderMin, option, widget)
            for part in SCROLL_BAR_PARTS:
                if scroll_bar_part(option, part, least).contains(pos):
                    return part
            return QStyle.SubControl.SC_None
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size():
            return super().hitTestComplexControl(control, option, pos, widget)
        with AsAtFullSize(option, factor, widget):
            return super().hitTestComplexControl(control, option, (QPointF(pos) / factor).toPoint(), widget)

    @override
    def drawPrimitive(self, element: QStyle.PrimitiveElement, option: QStyleOption, painter: QPainter, widget: QWidget | None = None) -> None:
        if draw_own_primitive(element, option, painter):  # in the theme's colours, at its real size (D-036)
            return
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size() or element in _INDICATORS:
            super().drawPrimitive(element, option, painter, widget)
        else:
            with DrawnAtRealSize(option, factor, widget):
                super().drawPrimitive(element, option, painter, widget)

    @override
    def drawControl(self, element: QStyle.ControlElement, option: QStyleOption, painter: QPainter, widget: QWidget | None = None) -> None:
        if element == QStyle.ControlElement.CE_ToolButtonLabel and isinstance(option, QStyleOptionToolButton) and not is_measuring_at_full_size():
            centred = QStyleOptionToolButton(option)
            _centre_beside_icon(centred)
            option = centred
        if draw_own_control(element, option, painter):  # in the theme's colours, at its real size (D-036)
            return
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size() or element in _INDICATOR_CONTROLS:
            super().drawControl(element, option, painter, widget)
            return
        with DrawnAtRealSize(option, factor, widget):
            super().drawControl(element, option, painter, widget)

    @override
    def drawComplexControl(self, control: QStyle.ComplexControl, option: QStyleOptionComplex, painter: QPainter,
                           widget: QWidget | None = None) -> None:
        # A group box passes its option on to the tick box in its title, so it is drawn as the tick boxes are; its frame is a part of
        # its own and comes through drawPrimitive at its real size.
        if draw_own_complex(self, control, option, painter, widget):  # in the theme's colours, at its real size (D-036)
            return
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size() or control == QStyle.ComplexControl.CC_GroupBox:
            super().drawComplexControl(control, option, painter, widget)
            return
        with DrawnAtRealSize(option, factor, widget):
            super().drawComplexControl(control, option, painter, widget)

    @override
    def standardIcon(self, standardIcon: QStyle.StandardPixmap, option: QStyleOption | None = None, widget: QWidget | None = None) -> QIcon:
        # The OK, Cancel, Yes, No and Close buttons of every window and dialog box carry our own icons in the program's theme: the
        # desktop's are coloured for the desktop's theme and could not be seen on a light window (D-030).
        # Every other icon is the program's own too, in the theme's colours, or none: never the desktop's or Qt's (D-036).
        name = OWN_ICONS.get(standardIcon)
        return own_icon(name) if name is not None else theme_icon(standardIcon)



def use_fusion(application: QApplication, platform: str = sys.platform) -> None:
    """At the start, before any window: Fusion on every system, scaled by the UI scaling, in the program's own light and dark colours,
    with its own outlines and button icons (D-030, D-031)."""
    # No icon theme of the desktop's: every icon a window asks for by name falls back to the style's, which are the program's own (D-036).
    QIcon.setThemeSearchPaths([])
    QIcon.setFallbackSearchPaths([])
    QIcon.setThemeName("")
    QIcon.setFallbackThemeName("")
    application.setStyle(ScaledStyle(QStyleFactory.create("Fusion"), platform))
