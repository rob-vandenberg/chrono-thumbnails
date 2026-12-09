"""The program's style (D-031), translated from Chrono IP Scanner's scaled_style.cpp (1.4.128).

UI scaling scales everything, not only the words: the circles and boxes, the padding of buttons and dropdowns, the slider, the scroll
bars, the spacing and the margins are all as large as the scale in use says. A layer over Qt's Fusion style, so whatever fits at 100 %
fits at every scale. It asks the scale in use each time, so a change takes effect at once. It also carries the program's own outlines
of tick boxes and round buttons and its own button icons (D-030)."""
import sys
from typing import cast, override

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, QSizeF
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPalette, QTransform
from PySide6.QtWidgets import (QApplication, QProxyStyle, QSizePolicy, QStyle, QStyleFactory, QStyleHintReturn, QStyleOption,
                               QStyleOptionButton, QStyleOptionComboBox, QStyleOptionComplex, QStyleOptionTab,
                               QStyleOptionTabWidgetFrame, QStyleOptionToolButton, QToolBar, QToolButton, QWidget)
from PySide6.QtCore import Qt

from chrono_thumbnails.ui.colours import OWN_ICONS, outline_indicator, own_icon
from chrono_thumbnails.ui.exactfont import exact_font, exact_pixel_size
from chrono_thumbnails.ui.programscale import is_measuring_at_full_size, program_scale, scaled_size, set_measuring_at_full_size

# --- Version ------------------------------------------------------------
__version__ = "scaledstyle.py 2.0.118"

# --- Version history ----------------------------------------------------
# v2.0.118: Initial release, translated from Chrono IP Scanner's scaled_style.cpp, with the own outlines and icons of D-030 (D-031)

LEAST_LINE_HEIGHT: int = 14  # the least height Qt gives the line of words in a dropdown or a field
ROUNDED_PARTS: int = 3  # how many parts of a tab are rounded: its ends, its icon and its button
ICON_GAP: int = 4  # Qt's own gap between the icon and the word of a tool button, in real pixels at every scale


class _Drawn:
    """While a control is drawn scaled: the scale of the painter, and the font the words are really drawn in, which the control
    measured itself with."""

    factor: float = 1.0
    words: QFont | None = None
    mapping: QTransform = QTransform()


def _field[T](option: QStyleOption, name: str, kind: type[T]) -> T:
    """A field of a style option: the stub of QStyleOption gives its fields no type."""
    del kind
    return cast(T, getattr(option, name))


def _part(widget: QWidget | None) -> QWidget:
    """The part a style is asked about, which may be none: the stub says it is always one."""
    return cast(QWidget, widget)


def scale_factor() -> float:
    return program_scale() / 100.0


def drawn_scale() -> float:
    """How much larger than it says a control is drawn at this moment; 1 when it is drawn as it is."""
    return 1.0 if _Drawn.words is None else _Drawn.factor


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


class DrawnScaled:
    """The style draws the control at its 100 % size into a painter enlarged or reduced by the scale, so every line, arrow, circle and
    gap of it is as large as the program draws itself, and keeps its shape. The words in it are drawn at their 100 % size into that
    painter, so they come out at the size of the words around them."""

    def __init__(self, option: QStyleOption | None, painter: QPainter | None, factor: float, widget: QWidget | None) -> None:
        self.asked = AsAtFullSize(option, factor, widget)
        self.painter = painter
        self.factor = factor
        self.words = QFont()
        self.words_were: QFont | None = None
        self.factor_was = 1.0
        self.mapping_was = QTransform()

    def __enter__(self) -> "DrawnScaled":
        self.asked.__enter__()
        painter = self.painter
        if painter is None:
            return self
        self.words = QFont(painter.font())
        self.words_were, self.factor_was, self.mapping_was = _Drawn.words, _Drawn.factor, _Drawn.mapping
        # The 100 % rectangle is laid onto the real one, across and down each by its own measure: by the bare percentage, the rounding
        # of the 100 % rectangle drew a control a pixel or more larger than its place, and its right and bottom edge were cut off. The
        # middle of its first and last pixel lands on the middle of the real first and last pixel, so a frame line on its edge is drawn
        # on a whole pixel inside the control: stretched edge to edge, it fell between two pixels at a screen ratio of 1, blended or
        # cut off.
        mapping = QTransform.fromScale(self.factor, self.factor)
        real, full = self.asked.real, self.asked.at_full_size
        if full.width() > 1 and full.height() > 1 and real.width() > 1 and real.height() > 1:
            across = (real.width() - 1.0) / (full.width() - 1.0)
            down = (real.height() - 1.0) / (full.height() - 1.0)
            mapping = QTransform(across, 0, 0, down, real.x() + 0.5 - (full.x() + 0.5) * across, real.y() + 0.5 - (full.y() + 0.5) * down)
        _Drawn.words, _Drawn.factor, _Drawn.mapping = self.words, self.factor, mapping
        painter.save()
        painter.setTransform(mapping, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setFont(_at_full_size_font(self.words, self.factor))
        return self

    def __exit__(self, *_: object) -> None:
        if self.painter is not None:
            self.painter.restore()
            _Drawn.words, _Drawn.factor, _Drawn.mapping = self.words_were, self.factor_was, self.mapping_was
        self.asked.__exit__()


# Rows of lists and menus are the exception: Qt works out and draws them from the words and the sizes of this style, which are already
# as large as the program draws them, and they carry a font of their own that would be reduced a second time.
_PRIMITIVES_DRAWN_DIRECTLY: frozenset[QStyle.PrimitiveElement] = frozenset({
    # Tick boxes and round buttons are drawn at their scaled size directly: drawn at 100 % into a reduced painter their one-pixel
    # outlines became half a pixel and faded out.
    QStyle.PrimitiveElement.PE_IndicatorCheckBox, QStyle.PrimitiveElement.PE_IndicatorRadioButton,
    QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck, QStyle.PrimitiveElement.PE_FrameFocusRect,
    # The frames of lists and text boxes too: drawn at 100 % into an enlarged painter, their right and bottom lines fell outside the
    # box at most scales and were cut off.
    QStyle.PrimitiveElement.PE_Frame,
    # The tab pane's frame likewise: its one-pixel pen, reduced or enlarged with the painter, was drawn lighter below 100 % and two
    # pixels wide above it, at a screen ratio of 1.
    QStyle.PrimitiveElement.PE_FrameTabWidget, QStyle.PrimitiveElement.PE_PanelLineEdit, QStyle.PrimitiveElement.PE_FrameLineEdit,
    QStyle.PrimitiveElement.PE_PanelItemViewItem, QStyle.PrimitiveElement.PE_PanelItemViewRow, QStyle.PrimitiveElement.PE_PanelMenu,
    QStyle.PrimitiveElement.PE_FrameMenu, QStyle.PrimitiveElement.PE_PanelMenuBar})
_CONTROLS_DRAWN_DIRECTLY: frozenset[QStyle.ControlElement] = frozenset({
    QStyle.ControlElement.CE_ShapedFrame, QStyle.ControlElement.CE_CheckBox, QStyle.ControlElement.CE_CheckBoxLabel,
    QStyle.ControlElement.CE_RadioButton, QStyle.ControlElement.CE_RadioButtonLabel, QStyle.ControlElement.CE_ItemViewItem,
    QStyle.ControlElement.CE_MenuItem, QStyle.ControlElement.CE_MenuBarItem, QStyle.ControlElement.CE_MenuBarEmptyArea,
    QStyle.ControlElement.CE_MenuEmptyArea, QStyle.ControlElement.CE_MenuScroller, QStyle.ControlElement.CE_MenuTearoff})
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
        if type != QStyle.ContentsType.CT_ToolButton or not isinstance(option, QStyleOptionToolButton) or not _is_toolbar_button(widget):
            return result
        # At least a square; the arrow of a button with a menu of its own comes on top of it.
        features = _field(option, "features", QStyleOptionToolButton.ToolButtonFeature)
        has_arrow = bool(features & QStyleOptionToolButton.ToolButtonFeature.MenuButtonPopup)
        arrow = self.pixelMetric(QStyle.PixelMetric.PM_MenuButtonIndicator, option, widget) if has_arrow else 0
        return QSize(max(result.width(), result.height() + arrow), result.height())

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
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size():
            return super().subControlRect(cc, opt, sc, _part(widget))
        with AsAtFullSize(opt, factor, widget):
            at_full_size = super().subControlRect(cc, opt, sc, _part(widget))
        return _scaled_rect(at_full_size, factor)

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
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size():
            return super().hitTestComplexControl(control, option, pos, widget)
        with AsAtFullSize(option, factor, widget):
            return super().hitTestComplexControl(control, option, (QPointF(pos) / factor).toPoint(), widget)

    @override
    def drawPrimitive(self, element: QStyle.PrimitiveElement, option: QStyleOption, painter: QPainter, widget: QWidget | None = None) -> None:
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size() or element in _PRIMITIVES_DRAWN_DIRECTLY:
            super().drawPrimitive(element, option, painter, widget)
            outline_indicator(element, option, painter)
            return
        with DrawnScaled(option, painter, factor, widget):
            super().drawPrimitive(element, option, painter, widget)

    @override
    def drawControl(self, element: QStyle.ControlElement, option: QStyleOption, painter: QPainter, widget: QWidget | None = None) -> None:
        if (element == QStyle.ControlElement.CE_ToolButtonLabel and _Drawn.words is not None and _Drawn.factor != 1.0
                and isinstance(option, QStyleOptionToolButton)):
            real = QStyleOptionToolButton(option)
            mapping = _Drawn.mapping
            setattr(real, "rect", mapping.mapRect(QRect(_field(option, "rect", QRect))))
            icon = _field(option, "iconSize", QSize)
            setattr(real, "iconSize", widget.iconSize() if isinstance(widget, QToolButton)
                    else QSize(round(icon.width() * _Drawn.factor), round(icon.height() * _Drawn.factor)))
            words = _Drawn.words
            setattr(real, "fontMetrics", QFontMetrics(words))
            _centre_beside_icon(real)
            measuring_was = is_measuring_at_full_size()
            _Drawn.words = None
            set_measuring_at_full_size(False)
            painter.save()
            painter.setTransform(mapping.inverted()[0] * painter.transform())
            painter.setFont(words)
            super().drawControl(element, real, painter, widget)
            painter.restore()
            set_measuring_at_full_size(measuring_was)
            _Drawn.words = words
            return
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size() or element in _CONTROLS_DRAWN_DIRECTLY:
            if element == QStyle.ControlElement.CE_ToolButtonLabel and isinstance(option, QStyleOptionToolButton) and not is_measuring_at_full_size():
                centred = QStyleOptionToolButton(option)
                _centre_beside_icon(centred)
                super().drawControl(element, centred, painter, widget)
                return
            super().drawControl(element, option, painter, widget)
            return
        with DrawnScaled(option, painter, factor, widget):
            super().drawControl(element, option, painter, widget)

    @override
    def drawComplexControl(self, control: QStyle.ComplexControl, option: QStyleOptionComplex, painter: QPainter,
                           widget: QWidget | None = None) -> None:
        # A group box is drawn at its scaled parts directly: the tick box in its title would otherwise fade out like any one-pixel
        # outline in a reduced painter. Its frame is a line, its title words, and both are as large as the program draws them already.
        factor = scale_factor()
        if factor == 1.0 or is_measuring_at_full_size() or control == QStyle.ComplexControl.CC_GroupBox:
            super().drawComplexControl(control, option, painter, widget)
            return
        with DrawnScaled(option, painter, factor, widget):
            super().drawComplexControl(control, option, painter, widget)

    @override
    def standardIcon(self, standardIcon: QStyle.StandardPixmap, option: QStyleOption | None = None, widget: QWidget | None = None) -> QIcon:
        # The OK, Cancel, Yes, No and Close buttons of every window and dialog box carry our own icons in the program's theme: the
        # desktop's are coloured for the desktop's theme and could not be seen on a light window (D-030).
        name = OWN_ICONS.get(standardIcon)
        return own_icon(name) if name is not None else super().standardIcon(standardIcon, option, widget)

    @override
    def drawItemText(self, painter: QPainter, rect: QRect, flags: int, pal: Qt.GlobalColor | QColor | QPalette, enabled: bool, text: str,
                     /, textRole: QPalette.ColorRole = QPalette.ColorRole.NoRole) -> None:
        # The words in a control drawn scaled are drawn in the font the control measured itself with, at their real size and not
        # reduced: words drawn at 100 % and reduced came out a little wider than the same words in the smaller font, and the end of
        # them was cut off.
        if _Drawn.words is None or _Drawn.factor == 1.0:
            super().drawItemText(painter, rect, flags, pal, enabled, text, textRole)
            return
        words = _Drawn.words
        mapping = _Drawn.mapping
        _Drawn.words = None
        # The copier laid the painter over the control on top of what it was; that alone is taken off again, and the place of the
        # words is laid over the control instead.
        painter.save()
        painter.setTransform(mapping.inverted()[0] * painter.transform())
        painter.setFont(words)
        super().drawItemText(painter, mapping.mapRect(rect), flags, pal, enabled, text, textRole)
        painter.restore()
        _Drawn.words = words


def use_fusion(application: QApplication, platform: str = sys.platform) -> None:
    """At the start, before any window: Fusion on every system, scaled by the UI scaling, in the program's own light and dark colours,
    with its own outlines and button icons (D-030, D-031)."""
    application.setStyle(ScaledStyle(QStyleFactory.create("Fusion"), platform))
