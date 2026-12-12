"""Sizes and places measured from the reference software's windows (APPLICATION-REQUIREMENTS 10.5.9, D-037): a Python translation of
Chrono IP Scanner's fixed_places, with the same parts. placed_size is only for a size measured from the reference software a window
copies; every other size uses scaled_size. Its factor is the program's own font size at 100 % against 7.5 points, so 10 / 7.5 with
Noto Sans 10 points; it never follows the desktop's text size."""
from dataclasses import dataclass
from typing import override

import shiboken6
from PySide6.QtCore import QEvent, QObject, QRect, Qt
from PySide6.QtGui import QFont, QPainter, QPaintEvent, QPalette
from PySide6.QtWidgets import QWidget

from chrono_thumbnails.ui.programscale import program_font_at_full_size, scaled_size, when_scaled

# --- Version ------------------------------------------------------------
__version__ = "fixedplaces.py 3.1.147"

# --- Version history ----------------------------------------------------
# v3.1.147: Initial release, translated from Chrono IP Scanner's fixed_places 0.0.3 (D-037)

REFERENCE_TEXT_POINTS = 7.5  # the reference software's windows are measured for text of 7.5 points of ours
PIXELS_OF_REFERENCE_TEXT = 10.0  # 7.5 points are 10 pixels at the standard 96 dots per inch


def reference_factor_for(font: QFont) -> float:
    if font.pointSizeF() > 0:
        return font.pointSizeF() / REFERENCE_TEXT_POINTS
    return font.pixelSize() / PIXELS_OF_REFERENCE_TEXT if font.pixelSize() > 0 else 1.0  # a font given in pixels


def reference_factor() -> float:
    return reference_factor_for(program_font_at_full_size())


def placed_size(at_reference: float) -> int:
    """A size of the reference software's, in pixels of the program at its scaling."""
    return scaled_size(at_reference * reference_factor())


@dataclass
class _Place:
    widget: QWidget
    at_full_size: QRect
    centred: bool


class FixedPlaces(QObject):
    """Puts widgets where the reference software has them, in its pixels at 100 %, and again whenever the program is scaled."""

    def __init__(self, area: QWidget, top: int = 0) -> None:
        super().__init__(area)
        self.area = area
        self.top = top  # the places are in the pixels of area, moved up by top: a part of a window gives the window's own places
        self.places: list[_Place] = []
        when_scaled(self, self.apply)
        # a part whose size is its own gets a new one after a new font or style, which Qt announces with a layout request to the area
        area.installEventFilter(self)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.area and event.type() == QEvent.Type.LayoutRequest:
            self.apply()
        return super().eventFilter(watched, event)

    def place(self, widget: QWidget, x: int, y: int, width: int, height: int) -> None:
        """At x, y; a width or a height of 0 is the widget's own."""
        widget.setParent(self.area)
        self.places.append(_Place(widget, QRect(x, y - self.top, width, height), False))
        self._apply_one(self.places[-1])

    def centre(self, widget: QWidget, x: int, middle: int, width: int = 0) -> None:
        """Its own height, its middle on the line middle; a width of 0 is its own."""
        widget.setParent(self.area)
        self.places.append(_Place(widget, QRect(x, middle - self.top, width, 0), True))
        self._apply_one(self.places[-1])

    def apply(self) -> None:
        for place in self.places:
            self._apply_one(place)

    @staticmethod
    def _apply_one(place: _Place) -> None:
        if not shiboken6.isValid(place.widget):
            return  # a widget that is gone has no place any more
        own = place.widget.sizeHint()
        at = place.at_full_size
        width = placed_size(at.width()) if at.width() > 0 else own.width()
        height = placed_size(at.height()) if at.height() > 0 else own.height()
        y = placed_size(at.y()) - height // 2 if place.centred else placed_size(at.y())
        place.widget.setGeometry(placed_size(at.x()), y, width, height)


class FlatLine(QWidget):
    """A line of one pixel, in the colour of the frames."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.palette().color(QPalette.ColorRole.Mid))
        painter.end()
