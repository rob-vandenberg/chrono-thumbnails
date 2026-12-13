"""The About window (APPLICATION-REQUIREMENTS 16, D-037): the program's name and version, its copyright, the link to its GitHub
repository, the licence in a field of its own with a scroll bar beside it, Check for Update and Close. A window, not a dialog box:
it can be resized and keeps its size and place."""

import sys
from pathlib import Path
from typing import override

from PySide6.QtCore import QFileInfo, QMargins, QRectF, QSize, Qt
from PySide6.QtGui import QFont, QIcon, QKeyEvent, QPainter, QPaintEvent, QPen, QShowEvent, QTextCursor
from PySide6.QtWidgets import (QAbstractSlider, QDialog, QFileIconProvider, QFrame, QGridLayout, QHBoxLayout, QLabel, QPlainTextEdit,
                               QPushButton, QScrollBar, QSizePolicy, QVBoxLayout, QWidget)

from chrono_thumbnails.core.language import N_, _
from chrono_thumbnails.core.programversion import program_version
from chrono_thumbnails.engine import updates
from chrono_thumbnails.ui import languageswitch
from chrono_thumbnails.ui.programscale import program_font_at_full_size, scaled_font, scaled_size, when_scaled
from chrono_thumbnails.ui.scaledsizes import (set_scaled_fixed_size, set_scaled_fixed_width, set_scaled_margins, set_scaled_minimum_height,
                                              set_scaled_minimum_width, set_scaled_window_size)
from chrono_thumbnails.ui.themedraw import GROUP_RADIUS_PX
from chrono_thumbnails.ui.themes import colour
from chrono_thumbnails.ui.updatewindows import Updates
from chrono_thumbnails.ui.windowplace import remember_place

# --- Version ------------------------------------------------------------
__version__ = "aboutwindow.py 3.1.159"

# --- Version history ----------------------------------------------------
# v3.1.159: The licence field's border has the colour and the rounded corners of a group frame (16.1 item 6)
# v3.1.150: Initial release (D-037)

PROGRAM = "Chrono Thumbnails"
TITLE_TEXT: str = N_("About {program}")
CHECK_TEXT: str = N_("Check for Update")
CLOSE_TEXT: str = N_("Close")
COPYRIGHT = "Copyright © 2026 Rob Vandenberg"  # the year of the first release; a name, never translated
REPOSITORY = "https://github.com/rob-vandenberg/chrono-thumbnails"
PLACE = "about_window"  # its size and place are kept under this key, never its title (2.2)

POINTS = 11.0  # the window's text, at 100 % (16.5)
FIRST_LINE_TIMES = 1.4  # the first line is bold at 1.4 x 11 pt
MARGIN = 18
ICON = 80
ICON_GAP = 18  # from the icon to the text lines, and from the icon to the licence field
FIELD = QSize(580, 286)  # the licence field with its 1 px border
FIELD_BORDER = 1
FIELD_PADDING = 12
BAR_GAP = 6
BAR_WIDTH = 18
ABOVE_BUTTONS = 24
CHECK_BUTTON = QSize(150, 36)
CLOSE_BUTTON = QSize(100, 36)
ANSWER_GAP = 16
ANSWER_WIDTH = 320
CONTENT = QSize(640, 480)  # the first and least size of the window's content: the sum of the parts above

LICENCE_NAME = "LICENSE"
INSTALLED_LICENCE = Path("/usr/share/doc/chrono-thumbnails") / LICENCE_NAME  # packaging/nfpm.yaml
INSTALLED_ICON = Path("/usr/share/icons/hicolor/scalable/apps/chrono-thumbnails.svg")  # packaging/nfpm.yaml, from art/ (G-51)
SOURCE_FOLDER = Path(__file__).resolve().parents[3]  # the project folder, when the program runs from its source


def licence_file() -> Path:
    """The licence of the installation package (APPLICATION-REQUIREMENTS 5.2): beside the program on Windows, in the documentation
    folder on Linux, and the project's own when the program runs from its source."""
    if updates.install_kind() == updates.WINDOWS:
        return Path(sys.argv[0]).resolve().parent / LICENCE_NAME
    if updates.install_kind() in (updates.DEB, updates.RPM):
        return INSTALLED_LICENCE
    return SOURCE_FOLDER / LICENCE_NAME


def without_hard_wraps(text: str) -> str:
    """The licence with the line breaks inside its sentences taken out, so it wraps to the width of its field. A line that ends a
    sentence, a paragraph, or comes before an indented line (a title, a numbered item, a new paragraph), keeps its break."""
    lines = text.replace("\r\n", "\n").split("\n")
    joined: list[str] = []
    for line in lines:
        previous = joined[-1] if joined else ""
        goes_on = line[:1].strip() != "" and (previous.rstrip()[-1:].isalnum() or previous.rstrip().endswith((",", "-")))
        if previous.strip() and goes_on:  # a sentence goes on at the left edge; a title and a numbered item start indented
            joined[-1] = previous.rstrip() + " " + line.strip()
        else:
            joined.append(line.rstrip())
    return "\n".join(joined).strip("\n")


def licence_text() -> str:
    try:
        return without_hard_wraps(licence_file().read_text("utf-8"))
    except (OSError, UnicodeDecodeError):
        return ""  # an installation without its licence shows an empty field, never a crash (OR-4)


def program_icon() -> QIcon:
    """The application icon, made from art/chrono-thumbnails.svg (G-51): the project's own when it runs from its source, the one the
    package installed on Linux, the one in the program file on Windows."""
    for path in (SOURCE_FOLDER / "art" / "chrono-thumbnails.svg", INSTALLED_ICON):
        if path.is_file():
            return QIcon(str(path))
    if sys.platform == "win32":
        return QFileIconProvider().icon(QFileInfo(str(Path(sys.argv[0]).resolve())))
    return QIcon()


class LicenceField(QFrame):
    """The text box of the licence: its 1 px border with the colour and the rounded corners of a group frame (16.1 item 6), 12 px
    between the border and the text."""

    def __init__(self, text: QPlainTextEdit) -> None:
        super().__init__()
        column = QVBoxLayout(self)
        set_scaled_margins(column, _margins(FIELD_BORDER + FIELD_PADDING))
        column.addWidget(text)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(colour("frame"), FIELD_BORDER))
        painter.setBrush(colour("base"))
        corner = float(scaled_size(GROUP_RADIUS_PX))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), corner, corner)  # the line on whole pixels


class LicenceText(QPlainTextEdit):
    """The licence: read-only, wrapped to its field; Up and Down scroll a line, Page Up and Page Down a page, Home and End go to the
    start and the end (16.1)."""

    KEYS = {Qt.Key.Key_Up: QAbstractSlider.SliderAction.SliderSingleStepSub,
            Qt.Key.Key_Down: QAbstractSlider.SliderAction.SliderSingleStepAdd,
            Qt.Key.Key_PageUp: QAbstractSlider.SliderAction.SliderPageStepSub,
            Qt.Key.Key_PageDown: QAbstractSlider.SliderAction.SliderPageStepAdd}
    ENDS = {Qt.Key.Key_Home: QTextCursor.MoveOperation.Start, Qt.Key.Key_End: QTextCursor.MoveOperation.End}

    @override
    def keyPressEvent(self, e: QKeyEvent) -> None:
        key = Qt.Key(e.key())
        if e.modifiers() not in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.KeypadModifier):
            super().keyPressEvent(e)
        elif key in self.KEYS:
            self.verticalScrollBar().triggerAction(self.KEYS[key])
        elif key in self.ENDS:
            # the cursor, not the scroll bar: a wrapped paragraph's lines are only known once it is laid out, so the scroll bar's end
            # grows as the end is reached; moving the cursor lays the last paragraph out and shows it
            self.moveCursor(self.ENDS[key])
            self.ensureCursorVisible()
        else:
            super().keyPressEvent(e)


def _margins(size: int) -> QMargins:
    return QMargins(size, size, size, size)


class AboutWindow(QDialog):
    """Section 16: F1 opens it; Escape and Close close it; Check for Update checks, even with Check for updates set to Never."""

    def __init__(self, checks: Updates | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.checks = checks
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowSystemMenuHint
                            | Qt.WindowType.WindowMinMaxButtonsHint | Qt.WindowType.WindowCloseButtonHint)
        self.setSizeGripEnabled(False)
        grid = QGridLayout(self)
        set_scaled_margins(grid, _margins(MARGIN))
        grid.setHorizontalSpacing(0)
        grid.setVerticalSpacing(0)

        self.icon = QLabel()
        set_scaled_fixed_size(self.icon, QSize(ICON, ICON))
        self.icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_line = QLabel()
        self.name_line.setTextFormat(Qt.TextFormat.PlainText)
        self.copyright_line = QLabel(COPYRIGHT)
        self.copyright_line.setTextFormat(Qt.TextFormat.PlainText)
        self.link_line = QLabel(f'<a href="{REPOSITORY}">{REPOSITORY}</a>')
        self.link_line.setTextFormat(Qt.TextFormat.RichText)
        self.link_line.setOpenExternalLinks(True)
        lines = QVBoxLayout()
        lines.setContentsMargins(0, 0, 0, 0)
        lines.setSpacing(0)
        lines.addWidget(self.name_line)  # at the top of the icon
        lines.addStretch(1)
        lines.addWidget(self.copyright_line)  # halfway between
        lines.addStretch(1)
        lines.addWidget(self.link_line)  # at the bottom of the icon
        self.lines = QWidget()
        self.lines.setLayout(lines)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(self.icon)
        self.icon_gap = QWidget()
        set_scaled_fixed_size(self.icon_gap, QSize(ICON_GAP, 1))
        top.addWidget(self.icon_gap)
        top.addWidget(self.lines, 1)
        grid.addLayout(top, 0, 0, 1, 3)
        self.below_icon = QWidget()
        set_scaled_fixed_size(self.below_icon, QSize(1, ICON_GAP))
        grid.addWidget(self.below_icon, 1, 0)

        self.text = LicenceText()
        self.text.setReadOnly(True)
        self.text.setFrameShape(QFrame.Shape.NoFrame)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.text.document().setDocumentMargin(0)
        self.text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)  # its scroll bar stands outside the border
        self.text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text.setPlainText(licence_text())
        self.field = LicenceField(self.text)
        set_scaled_minimum_width(self.field, FIELD.width())
        set_scaled_minimum_height(self.field, FIELD.height())
        self.field.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grid.addWidget(self.field, 2, 0)
        self.bar_gap = QWidget()
        set_scaled_fixed_size(self.bar_gap, QSize(BAR_GAP, 1))
        grid.addWidget(self.bar_gap, 2, 1)
        self.bar = QScrollBar(Qt.Orientation.Vertical)  # always shown, with its arrows
        set_scaled_fixed_width(self.bar, BAR_WIDTH)
        grid.addWidget(self.bar, 2, 2)
        inner = self.text.verticalScrollBar()
        inner.rangeChanged.connect(self._follow_range)
        inner.valueChanged.connect(self.bar.setValue)
        self.bar.valueChanged.connect(inner.setValue)
        self.above_buttons = QWidget()
        set_scaled_fixed_size(self.above_buttons, QSize(1, ABOVE_BUTTONS))
        grid.addWidget(self.above_buttons, 3, 0)

        self.check_button = QPushButton()
        self.check_button.setObjectName("check")
        set_scaled_fixed_size(self.check_button, CHECK_BUTTON)
        self.check_button.setAutoDefault(False)
        self.answer = QLabel("")
        self.answer.setTextFormat(Qt.TextFormat.PlainText)
        self.answer.setWordWrap(True)
        set_scaled_fixed_width(self.answer, ANSWER_WIDTH)
        self.close_button = QPushButton()
        self.close_button.setObjectName("close")
        set_scaled_fixed_size(self.close_button, CLOSE_BUTTON)
        self.close_button.setAutoDefault(False)
        self.close_button.setDefault(True)  # Close is the default button
        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(0)
        buttons.addWidget(self.check_button)
        self.answer_gap = QWidget()
        set_scaled_fixed_size(self.answer_gap, QSize(ANSWER_GAP, 1))
        buttons.addWidget(self.answer_gap)
        buttons.addWidget(self.answer)
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        grid.addLayout(buttons, 4, 0, 1, 3)
        grid.setRowStretch(2, 1)
        grid.setColumnStretch(0, 1)

        self.check_button.clicked.connect(self.check)
        self.close_button.clicked.connect(self.reject)
        if checks is not None:
            checks.answered.connect(self.answer.setText)
        else:
            self.check_button.setEnabled(False)
        when_scaled(self, self._scaled)
        languageswitch.notifier().changed.connect(self._set_texts)
        self._set_texts()
        set_scaled_window_size(self, CONTENT)
        remember_place(self, PLACE)
        self.text.setFocus()  # the licence text has the keyboard focus (16.1)

    def _set_texts(self) -> None:
        self.setWindowTitle(_(TITLE_TEXT).format(program=PROGRAM))
        self.name_line.setText(f"{PROGRAM} {program_version()}")
        self.check_button.setText(_(CHECK_TEXT))
        self.close_button.setText(_(CLOSE_TEXT))

    def _scaled(self) -> None:
        """11 pt, the first line bold at 1.4 x 11 pt, both scaled with the UI scaling; the icon at its scaled size."""
        plain = QFont(program_font_at_full_size())
        plain.setPointSizeF(POINTS)
        self.setFont(scaled_font(plain))
        first = QFont(plain)
        first.setPointSizeF(POINTS * FIRST_LINE_TIMES)
        first.setBold(True)
        self.name_line.setFont(scaled_font(first))
        size = scaled_size(ICON)
        self.icon.setPixmap(program_icon().pixmap(QSize(size, size), self.devicePixelRatioF()))

    def _follow_range(self, least: int, most: int) -> None:
        inner = self.text.verticalScrollBar()
        self.bar.setRange(least, most)
        self.bar.setPageStep(inner.pageStep())
        self.bar.setSingleStep(inner.singleStep())
        self.bar.setValue(inner.value())

    def check(self) -> None:
        """Checks GitHub by hand, also with the setting Never; a newer version opens the offer (11.2)."""
        if self.checks is not None:
            self.checks.check_now()

    @override
    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.text.setFocus()
