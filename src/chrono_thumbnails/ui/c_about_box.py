# SPDX-License-Identifier: AGPL-3.0-only
#
# CAboutBox, the About window of every Chrono program.
# Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU Affero General Public License version 3 as
# published by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Affero
# General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

"""The About window of the application requirements, chapter 16, the Python/PySide6 copy of c_about_box.h and
c_about_box.cpp: the program's icon, name and version, copyright and repository link, the license in a field of its
own with its scroll bar beside it, Check for Update and Close. A window, not a dialog box: it can be resized, and the
program keeps its size and place (section 2.3). Every size is given at 100% and goes through the program's scaling
(setScaling). The look of the scroll bar and the buttons comes from the program's own style; the colours from the
program's palette, and the license field's border from setFrameColour. See README.md."""

from collections.abc import Callable
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import ClassVar, override

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QKeyEvent, QPainter, QPaintEvent, QPalette, QPen, QShowEvent, QTextCursor
from PySide6.QtWidgets import (QAbstractSlider, QApplication, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QPlainTextEdit, QPushButton, QScrollBar, QSizePolicy, QVBoxLayout, QWidget)

# --- Version ------------------------------------------------------------
__version__ = "c_about_box.py 1.0.1"

# --- Version history ----------------------------------------------------
# 1.0.1: The window's and the field's layouts kept in attributes: layout() may be None to a type checker
# 1.0.0: Initial release, written from the application requirements, chapter 16

# Chapter 16.1, every size at 100%.
POINTS = 11.0  # the window's text
FIRST_LINE_TIMES = 1.4  # the first line is bold at 1.4 x 11 pt
MARGIN = 18
ICON_SIZE = 80
ICON_GAP = 18  # from the icon to the text lines, and from the icon to the license field
FIELD = QSize(580, 286)  # the license field with its 1 px border
FIELD_BORDER = 1  # a 1 px line at every scale
FIELD_PADDING = 12
BAR_GAP = 6
BAR_WIDTH = 18
ABOVE_BUTTONS = 24
CHECK_BUTTON = QSize(150, 36)
CLOSE_BUTTON = QSize(100, 36)
ANSWER_GAP = 16
ANSWER_WIDTH = 320
CONTENT = QSize(640, 480)  # the first and least size of the window's content

DARK_FRAME = QColor(0x30, 0x33, 0x36)  # `frame` of section 9.2
LIGHT_FRAME = QColor(0xC6, 0xC8, 0xCA)


@dataclass
class Program:
    display_name: str  # the program's display name, without the version
    version: str  # without "v" in front
    first_release_year: int
    repository_url: str = ""  # empty: no link line and no Check for Update button
    icon: QIcon = field(default_factory=QIcon)  # the application icon
    license_file: Path | None = None  # the full path of the file LICENSE of the installation package


def _license_text(path: Path | None) -> str:
    if path is None:
        return ""
    try:
        text = path.read_text("utf-8")
    except (OSError, UnicodeDecodeError):
        return ""  # an installation without its license shows an empty field
    return text.replace("\r\n", "\n").strip("\n")  # only the empty lines at the start and the end: a title keeps its spaces


class _LicenseField(QFrame):
    """The license field: a 1 px border with the colour and the rounded corners of a group frame, the `base` colour
    inside, 12 px between the border and the text."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.radius = 4.0

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(CAboutBox.frameColour(self.palette()), FIELD_BORDER))
        painter.setBrush(self.palette().color(QPalette.ColorRole.Base))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), self.radius, self.radius)  # on whole pixels


class _LicenseText(QPlainTextEdit):
    """The license text: read-only; Up and Down scroll a line, Page Up and Page Down a page, Home and End go to the
    start and the end."""

    STEPS: ClassVar[dict[Qt.Key, QAbstractSlider.SliderAction]] = {
        Qt.Key.Key_Up: QAbstractSlider.SliderAction.SliderSingleStepSub,
        Qt.Key.Key_Down: QAbstractSlider.SliderAction.SliderSingleStepAdd,
        Qt.Key.Key_PageUp: QAbstractSlider.SliderAction.SliderPageStepSub,
        Qt.Key.Key_PageDown: QAbstractSlider.SliderAction.SliderPageStepAdd}
    ENDS: ClassVar[dict[Qt.Key, QTextCursor.MoveOperation]] = {
        Qt.Key.Key_Home: QTextCursor.MoveOperation.Start, Qt.Key.Key_End: QTextCursor.MoveOperation.End}

    @override
    def keyPressEvent(self, e: QKeyEvent) -> None:
        key = Qt.Key(e.key())
        if e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier != Qt.KeyboardModifier.NoModifier:
            super().keyPressEvent(e)
        elif key in self.STEPS:
            self.verticalScrollBar().triggerAction(self.STEPS[key])
        elif key in self.ENDS:
            # the cursor, not the scroll bar: the last paragraphs are laid out only when they are reached, so the
            # scroll bar's end grows on the way; moving the cursor lays them out and shows the end
            self.moveCursor(self.ENDS[key])
            self.ensureCursorVisible()
        else:
            super().keyPressEvent(e)


def _spacer(parent: QWidget) -> QWidget:
    widget = QWidget(parent)
    widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    return widget


class CAboutBox(QDialog):
    """Chapter 16: Escape and Close close it; Check for Update emits checkForUpdateRequested."""

    checkForUpdateRequested = Signal()

    _scaling: ClassVar[list[Callable[[int], int]]] = []
    _frame_colour: ClassVar[list[Callable[[], QColor]]] = []
    _frame_radius: ClassVar[list[float]] = [4.0]
    _translate: ClassVar[list[Callable[[str], str]]] = []

    @staticmethod
    def setScaling(scaled: Callable[[int], int]) -> None:
        """The program's own: a size at 100% to the size at its UI scaling now. Without it, CAboutBox draws at 100%."""
        CAboutBox._scaling[:] = [scaled]

    @staticmethod
    def setFrameColour(colour: Callable[[], QColor]) -> None:
        """The palette's `frame` colour of the theme now (section 9.2). Without it, the master's dark or light value."""
        CAboutBox._frame_colour[:] = [colour]

    @staticmethod
    def setFrameRadius(pixels_at_full_size: float) -> None:
        """The corner radius of the program's group frames, at 100%. Without it, 4."""
        CAboutBox._frame_radius[:] = [pixels_at_full_size]

    @staticmethod
    def setTranslation(translate: Callable[[str], str]) -> None:
        """The program's own translation of a text ("About {program}", "Check for Update", "Close")."""
        CAboutBox._translate[:] = [translate]

    @staticmethod
    def frameColour(palette: QPalette) -> QColor:
        if CAboutBox._frame_colour:
            return CAboutBox._frame_colour[0]()
        dark = palette.color(QPalette.ColorRole.Window).lightness() < 128
        return DARK_FRAME if dark else LIGHT_FRAME

    @staticmethod
    def _scaled(pixels_at_full_size: int) -> int:
        return CAboutBox._scaling[0](pixels_at_full_size) if CAboutBox._scaling else pixels_at_full_size

    @staticmethod
    def _tr(text: str) -> str:
        return CAboutBox._translate[0](text) if CAboutBox._translate else text

    def __init__(self, program: Program, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.program = program
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowSystemMenuHint
                            | Qt.WindowType.WindowMinMaxButtonsHint | Qt.WindowType.WindowCloseButtonHint)
        self.setSizeGripEnabled(False)
        has_repository = bool(program.repository_url)

        self.grid = grid = QGridLayout(self)
        grid.setHorizontalSpacing(0)
        grid.setVerticalSpacing(0)

        # The icon and the three text lines: line 1 at the top of the icon, line 3 at its bottom, line 2 halfway.
        self.icon = QLabel(self)
        self.icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_line = QLabel(self)
        self.name_line.setTextFormat(Qt.TextFormat.PlainText)
        self.copyright_line = QLabel(f"Copyright © {program.first_release_year} Rob Vandenberg", self)
        self.copyright_line.setTextFormat(Qt.TextFormat.PlainText)
        self.link_line = QLabel(self)
        self.link_line.setTextFormat(Qt.TextFormat.RichText)
        self.link_line.setOpenExternalLinks(True)
        url = escape(program.repository_url)
        self.link_line.setText(f'<a href="{url}">{url}</a>')
        self.lines = QWidget(self)
        lines = QVBoxLayout(self.lines)
        lines.setContentsMargins(0, 0, 0, 0)
        lines.setSpacing(0)
        lines.addWidget(self.name_line)
        lines.addStretch(1)
        lines.addWidget(self.copyright_line)
        if has_repository:
            lines.addStretch(1)
            lines.addWidget(self.link_line)
        else:  # the second line aligns with the bottom of the icon
            self.link_line.hide()
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(0)
        top.addWidget(self.icon)
        self.icon_gap = _spacer(self)
        top.addWidget(self.icon_gap)
        top.addWidget(self.lines, 1)
        grid.addLayout(top, 0, 0, 1, 3)
        self.below_icon = _spacer(self)
        grid.addWidget(self.below_icon, 1, 0)

        # The license field, and its scroll bar beside it, outside its border.
        self.text = _LicenseText(self)
        self.text.setReadOnly(True)
        self.text.setFrameShape(QFrame.Shape.NoFrame)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.text.document().setDocumentMargin(0)
        self.text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text.setPlainText(_license_text(program.license_file))
        self.field = _LicenseField(self)
        self.in_field = in_field = QVBoxLayout(self.field)
        in_field.setSpacing(0)
        in_field.addWidget(self.text)
        self.field.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grid.addWidget(self.field, 2, 0)
        self.bar_gap = _spacer(self)
        grid.addWidget(self.bar_gap, 2, 1)
        self.bar = QScrollBar(Qt.Orientation.Vertical, self)  # always shown
        self.bar.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        grid.addWidget(self.bar, 2, 2)
        inner = self.text.verticalScrollBar()
        inner.rangeChanged.connect(self._follow_range)
        inner.valueChanged.connect(self.bar.setValue)
        self.bar.valueChanged.connect(inner.setValue)
        self.above_buttons = _spacer(self)
        grid.addWidget(self.above_buttons, 3, 0)

        # Check for Update in the bottom left with its answer beside it, Close in the bottom right.
        self.check_button = QPushButton(self)
        self.check_button.setAutoDefault(False)
        self.answer_gap = _spacer(self)
        self.answer = QLabel(self)
        self.answer.setTextFormat(Qt.TextFormat.PlainText)
        self.answer.setWordWrap(True)
        self.close_button = QPushButton(self)
        self.close_button.setAutoDefault(False)
        self.close_button.setDefault(True)
        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(0)
        buttons.addWidget(self.check_button)
        buttons.addWidget(self.answer_gap)
        buttons.addWidget(self.answer)
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        grid.addLayout(buttons, 4, 0, 1, 3)
        if not has_repository:
            self.check_button.hide()
            self.answer_gap.hide()
            self.answer.hide()
        grid.setRowStretch(2, 1)
        grid.setColumnStretch(0, 1)

        self.check_button.clicked.connect(self.checkForUpdateRequested)
        self.close_button.clicked.connect(self.reject)

        self.retranslate()
        self.rescale()
        self.resize(self.minimumSize())
        self.text.setFocus()

    def setUpdateAnswer(self, text: str) -> None:
        """The answer beside Check for Update."""
        self.answer.setText(text)

    def rescale(self) -> None:
        """Call after the program's UI scaling changed."""
        s = CAboutBox._scaled
        factor = s(1000) / 1000.0
        plain = QFont(QApplication.font())
        plain.setPointSizeF(POINTS * factor)
        self.setFont(plain)
        first = QFont(plain)
        first.setPointSizeF(POINTS * FIRST_LINE_TIMES * factor)
        first.setBold(True)
        self.name_line.setFont(first)

        icon = s(ICON_SIZE)
        self.icon.setFixedSize(icon, icon)
        self.icon.setPixmap(self.program.icon.pixmap(QSize(icon, icon), self.devicePixelRatioF()))
        self.lines.setFixedHeight(icon)
        self.icon_gap.setFixedSize(s(ICON_GAP), 1)
        self.below_icon.setFixedSize(1, s(ICON_GAP))
        self.grid.setContentsMargins(s(MARGIN), s(MARGIN), s(MARGIN), s(MARGIN))

        inside = FIELD_BORDER + s(FIELD_PADDING)
        self.in_field.setContentsMargins(inside, inside, inside, inside)
        self.field.setMinimumSize(s(FIELD.width()), s(FIELD.height()))
        self.field.radius = CAboutBox._frame_radius[0] * factor
        self.bar_gap.setFixedSize(s(BAR_GAP), 1)
        self.bar.setFixedWidth(s(BAR_WIDTH))
        self.above_buttons.setFixedSize(1, s(ABOVE_BUTTONS))
        self.check_button.setFixedSize(s(CHECK_BUTTON.width()), s(CHECK_BUTTON.height()))
        self.answer_gap.setFixedSize(s(ANSWER_GAP), 1)
        self.answer.setFixedWidth(s(ANSWER_WIDTH))
        self.close_button.setFixedSize(s(CLOSE_BUTTON.width()), s(CLOSE_BUTTON.height()))

        self.setMinimumSize(s(CONTENT.width()), s(CONTENT.height()))
        self.field.update()

    def retranslate(self) -> None:
        """Call after the program's language changed; also called by itself on QEvent.LanguageChange."""
        self.setWindowTitle(CAboutBox._tr("About {program}").format(program=self.program.display_name))
        self.name_line.setText(f"{self.program.display_name} {self.program.version}")
        self.check_button.setText(CAboutBox._tr("Check for Update"))
        self.close_button.setText(CAboutBox._tr("Close"))

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate()
        super().changeEvent(event)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.text.setFocus()  # the license text has the keyboard focus

    def _follow_range(self, least: int, most: int) -> None:
        inner = self.text.verticalScrollBar()
        self.bar.setRange(least, most)
        self.bar.setPageStep(inner.pageStep())
        self.bar.setSingleStep(inner.singleStep())
        self.bar.setValue(inner.value())
