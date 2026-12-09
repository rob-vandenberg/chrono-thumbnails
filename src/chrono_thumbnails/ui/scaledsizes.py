"""Sizes at 100 %, each of which follows the UI scaling while the program runs (D-031), translated from Chrono IP Scanner's
scaled_sizes.cpp (1.4.128). A size the program sets itself goes through one of these, never as a bare number of pixels."""
from typing import override

from PySide6.QtCore import QEvent, QMargins, QMetaObject, QObject, QSize, QSizeF, Qt, Slot
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QAbstractButton, QBoxLayout, QGridLayout, QHeaderView, QLayout, QSizePolicy, QSpacerItem, QWidget

from chrono_thumbnails.ui.programscale import program_scale, scaled_size, when_scaled

# --- Version ------------------------------------------------------------
__version__ = "scaledsizes.py 2.0.118"

# --- Version history ----------------------------------------------------
# v2.0.118: Initial release, translated from Chrono IP Scanner's scaled_sizes.cpp (D-031)

LARGEST_PART_OF_SCREEN: float = 0.9


def _factor() -> float:
    return program_scale() / 100.0


def _scaled_margins(margins: QMargins) -> QMargins:
    return QMargins(scaled_size(margins.left()), scaled_size(margins.top()), scaled_size(margins.right()), scaled_size(margins.bottom()))


class WindowSize(QObject):
    """Keeps the size of a window as it would be at 100 %."""

    def __init__(self, window: QWidget, size: QSize) -> None:
        super().__init__(window)
        self.window = window
        self.at_full_size = QSizeF(size)
        if size.height() <= 0:
            self.at_full_size.setHeight(window.sizeHint().height() / _factor())
        self.given = QSize()
        self.fitting = False
        window.installEventFilter(self)
        when_scaled(self, self._scaled)

    def _scaled(self) -> None:
        if self.window.isVisible():  # after the layout has measured itself in the new scale
            self.fitting = True
            QMetaObject.invokeMethod(self, "fit", Qt.ConnectionType.QueuedConnection)
        else:
            self.fit()

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (event.type() == QEvent.Type.Resize and isinstance(event, QResizeEvent) and self.window.isVisible() and not self.fitting
                and not self.window.isMaximized() and event.size() != self.given):
            self.at_full_size = QSizeF(event.size()) / _factor()
        return super().eventFilter(watched, event)

    @Slot()
    def fit(self) -> None:
        self.fitting = True
        size = (self.at_full_size * _factor()).toSize()
        screen = self.window.screen()
        if screen is not None:
            size = size.boundedTo((QSizeF(screen.availableGeometry().size()) * LARGEST_PART_OF_SCREEN).toSize())
        self.given = size
        if not self.window.isMaximized():
            self.window.resize(size)
        self.given = self.window.size()
        self.fitting = False


class SectionWidth(QObject):
    """Keeps the width of a column as it would be at 100 %."""

    def __init__(self, header: QHeaderView, section: int, width: int) -> None:
        super().__init__(header)
        self.header = header
        self.section = section
        self.at_full_size = float(width)
        self.fitting = False
        header.sectionResized.connect(self._resized)
        when_scaled(self, self._scaled)

    def _resized(self, resized: int, old: int, size: int) -> None:
        if resized == self.section and not self.fitting:
            self.at_full_size = size / _factor()

    def _scaled(self) -> None:
        self.fitting = True
        self.header.resizeSection(self.section, scaled_size(self.at_full_size))
        self.fitting = False


def set_scaled_margins(part: QLayout | QWidget, margins: QMargins) -> None:
    when_scaled(part, lambda: part.setContentsMargins(_scaled_margins(margins)))


def set_scaled_spacing(layout: QLayout, spacing: int) -> None:
    when_scaled(layout, lambda: layout.setSpacing(scaled_size(spacing)))


def add_scaled_spacing(layout: QBoxLayout, size: int) -> None:
    spacer = QSpacerItem(0, 0)
    layout.addSpacerItem(spacer)

    def apply() -> None:
        across = layout.direction() in (QBoxLayout.Direction.LeftToRight, QBoxLayout.Direction.RightToLeft)
        scaled = scaled_size(size)
        spacer.changeSize(scaled if across else 0, 0 if across else scaled,
                          QSizePolicy.Policy.Fixed if across else QSizePolicy.Policy.Minimum,
                          QSizePolicy.Policy.Minimum if across else QSizePolicy.Policy.Fixed)
        layout.invalidate()

    when_scaled(layout, apply)


def set_scaled_column_minimum_width(layout: QGridLayout, column: int, width: int) -> None:
    when_scaled(layout, lambda: layout.setColumnMinimumWidth(column, scaled_size(width)))


def set_scaled_fixed_width(widget: QWidget, width: int) -> None:
    when_scaled(widget, lambda: widget.setFixedWidth(scaled_size(width)))


def set_scaled_fixed_height(widget: QWidget, height: int) -> None:
    when_scaled(widget, lambda: widget.setFixedHeight(scaled_size(height)))


def set_scaled_fixed_size(widget: QWidget, size: QSize) -> None:
    when_scaled(widget, lambda: widget.setFixedSize(scaled_size(size.width()), scaled_size(size.height())))


def set_scaled_minimum_width(widget: QWidget, width: int) -> None:
    when_scaled(widget, lambda: widget.setMinimumWidth(scaled_size(width)))


def set_scaled_minimum_height(widget: QWidget, height: int) -> None:
    when_scaled(widget, lambda: widget.setMinimumHeight(scaled_size(height)))


def set_scaled_maximum_width(widget: QWidget, width: int) -> None:
    when_scaled(widget, lambda: widget.setMaximumWidth(scaled_size(width)))


def set_scaled_icon_size(button: QAbstractButton, size: int) -> None:
    when_scaled(button, lambda: button.setIconSize(QSize(scaled_size(size), scaled_size(size))))


def set_scaled_window_size(window: QWidget, size: QSize) -> WindowSize:
    """The window's size at 100 %, kept as the scale changes; a height of 0 takes the window's own."""
    return WindowSize(window, size)


def set_scaled_section(header: QHeaderView, section: int, width: int) -> SectionWidth:
    return SectionWidth(header, section, width)
