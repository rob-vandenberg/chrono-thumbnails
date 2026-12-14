"""The main window, laid out as the reference program's (decisions D-015, D-017): Profiles, Environment and Settings on the left, Progress with
the progress bar below the queue of videos, the four move buttons above it, Add Folders and Add Files below it, and the profile with the videos at
the same time. Start, Stop and the list buttons stand in the column right of the list (D-018 item 15). Videos are files, or web addresses added
with Add URL or dropped (D-027)."""
import threading
import time
from collections.abc import Callable
from enum import Enum
from datetime import datetime
from pathlib import Path
from typing import cast, override

from PySide6.QtCore import QByteArray, QEvent, QItemSelectionModel, QMargins, QObject, QPointF, QRect, QSize, Qt, QUrl
from PySide6.QtGui import (QColor, QIcon, QKeySequence, QShortcut, QCloseEvent, QDragEnterEvent, QDragLeaveEvent, QDropEvent, QPainter,
                           QPalette, QPixmap, QPolygonF)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QBoxLayout, QCheckBox, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                               QMainWindow, QProgressBar, QProxyStyle, QPushButton, QSizePolicy, QSpacerItem, QSpinBox, QStyle, QStyleFactory, QStyleOption,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from chrono_thumbnails.config.fields import GENERAL, LAYOUT
from chrono_thumbnails.config.profile import QT_INT_LIMIT, Profile, list_profiles, load_profile, reason_of, save_profile
from chrono_thumbnails.config.shortcuts import ESCAPE_KEY
from chrono_thumbnails.config.settings import ITEM_COLUMNS, ProgramSettings, Settings, load_settings, save_settings
from chrono_thumbnails.core.language import N_, _, ngettext
from chrono_thumbnails.core.programversion import program_version
from chrono_thumbnails.core.sheetname import combined_name
from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.core.webaddress import Video, WebAddress, video_of, web_address
from chrono_thumbnails.core.videonames import chosen_extensions
from chrono_thumbnails.engine.filelist import collect_videos, is_video_name
from chrono_thumbnails.engine.jobs import CancelledJob
from chrono_thumbnails.engine.orphans import delete_orphans, orphan_folder
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.ui.colours import apply_colours, faded, readable_on
from chrono_thumbnails.ui import languageswitch
from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.ui.combine import combine_sheets
from chrono_thumbnails.ui.ownwindows import (
    DropsDown, ask_folder_and_subfolders, ask_lines, ask_open_file, ask_open_files, ask_save_file, tell, warn,
)
from chrono_thumbnails.ui.windowplace import fixed_dialog
from chrono_thumbnails.ui.runner import BackgroundRun
from chrono_thumbnails.ui.programscale import program_scale, scaled_size, when_scaled
from chrono_thumbnails.ui.scaledsizes import add_scaled_spacing, set_scaled_margins
from chrono_thumbnails.ui.scaledstyle import ScaledStyle
from chrono_thumbnails.ui.settingswindow import SettingsWindow
from chrono_thumbnails.ui.sheet import clock
from chrono_thumbnails.ui.aboutbox import about_box
from chrono_thumbnails.ui.c_about_box import CAboutBox
from chrono_thumbnails.ui.updatewindows import Updates
from chrono_thumbnails.ui.sheetjob import SheetResult, make_sheet, not_yet_working, read_source

# --- Version ------------------------------------------------------------
__version__ = "mainwindow.py 3.1.161"

# --- Version history ----------------------------------------------------
# v3.1.161: F1 opens CAboutBox, the shared About window (D-040)
# v3.1.158: Every key but Esc is the one Settings > Keyboard shortcuts gives its action (D-039)
# v3.1.154: The Stop question is a CMessageBox, which scales with the program (D-038)
# v3.1.150: F1 opens the About window (D-037)
# v3.0.141: 12 between the window edge and its content, scaled (the application requirements, 2.5)
# v3.0.139: Videos at the same time 50 pixels narrower (the owner's mock-up)
# v3.0.132: One _place_rows and _blank_pixmap; queue_items used; orphan_folder and combined_name from below; comments (D-034)
# v3.0.131: unreadable in the language in use with ffprobe's reason on hover; every text of the Size cell measured; no limit of 1024 videos at the same time; settings that cannot be written are said (D-034)
# v3.0.130: Each file window and Add URL keeps its own place; every message and the Stop question are dialog boxes of a fixed size (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.120: stop_for_leaving: an update or a factory reset stops a busy run without a question (D-032)
# v2.0.118: The window keeps its size while its contents follow the UI scaling: air, margins, columns, rows and signs (D-031)
# v2.0.116: The Settings button and Ctrl+S open the Settings window on General, the cogwheel on Layout (D-030)
# v2.0.115: A cogwheel just right of the profile opens the Settings window, as the Settings button does (D-018 item 18)
# v2.0.100: The left column is gone: one Settings button under Clear All opens the one Settings window; Ctrl+S opens it (D-029)
# v1.0.77: The sort line goes off with an empty list, and a move button that is off shows its sign greyed (D-018 item 15)
# v1.0.76: The home screen as the owner drew it: the profile above the list, Items on the Progress line, the list files in the bottom row, Include subfolders in the Add Folders window (D-018 item 16)
# v1.0.75: Every window the program opens is its own, the drop-down opens downwards, and closing waits for the readers of the lengths (D-017)
# v1.0.74: "Sort:" before the two sort buttons; the window's cross asks the same question as Stop (D-018 item 15)
# v1.0.73: Top, Up, Down and Bottom above the list; Start and Stop at the top of the column beside it; Stop asks first and
#          holds the run while it asks (D-018 item 15)
# v0.0.72: The sort in use is drawn in the window\'s selection colour: the button is on (checkable), not held down (D-018 item 12)
# v0.0.70: Two sort buttons above the list, each up, down or off; Import and Export of the file list; the keyboard shortcuts
#          of the reference program (D-018)
# v0.0.69: The orphan clean-up goes through the output folder in the background, so the window never waits (D-026 item 10)
# v0.0.68: The ticked video extensions decide what is added; the orphan sheets of Your folder go at Start (D-017, D-026)
# v0.0.65: The combined picture is named after the folder of the first video; a sheet of a web address goes to the "Internet"
#          folder of the settings folder (D-027)
# v0.0.64: A video's notes take one line under the list
# v0.0.63: Combine takes every sheet of a video skipped as existing, the parts of Multi-Files too (D-027)
# v0.0.61: Add URL and dropped web links add videos by web address, their size "?" until it is read; the sheets of a web address go
#          to the folder chosen last for adding files; Combine all files into one picture after a run (D-027, D-014)
# v0.0.60: A run passes its start to every video for the folder of the run; the Size cell's hover names every sheet saved (D-026)
# v0.0.55: The progress bars are drawn by the style in use (Fusion on Windows), so they are dark in Dark too
# v0.0.52: The saved Colours choice is applied at start (D-017)
# v0.0.50: The two Tab order calls of 0.0.44 are gone: they ran before the buttons were in the window and only gave a warning
# v0.0.48: Add Files leaves a file that is no video out silently; a dropped address that is no local file is named under the list (D-014)
# v0.0.46: The text on both progress bars is drawn plainly in the normal text colour, also past 50 %: no white, no shadow
# v0.0.45: The text on both progress bars keeps the normal text colour past 50 % instead of turning white
# v0.0.44: Clear All is the bottom button, below Clear Completed, also for Tab (D-018)
# v0.0.43: The Progress bar under the list keeps its full width on Windows too, with its text centred on it (D-017)
# v0.0.42: The progress bar in the Size cell fills the cell on Windows too, with its text centred on it (D-018)
# v0.0.40: The title is the program's display name with the version, so the system does not add the name a second time
# v0.0.39: The title bar shows the version after the name
# v0.0.28: During a run no current-row frame either: the current row is cleared and the list takes no keyboard focus (D-018)
# v0.0.27: No row is selected during a run: Start clears the selection, and selecting works again when the run ends (D-018)
# v0.0.25: During a run the list scrolls just far enough that the row of each video that starts is in view (D-018)
# v0.0.23: The message under the list shows only real errors: no line for a dropped file that is no video, none for an add without videos
# v0.0.22: Start makes every row again, finished ones too, and can be used whenever the list has rows; "Done" is called "Progress" (D-018)
# v0.0.19: come_forward: another start of the program brings this window to the front (D-019)
# v0.0.18: "Clear All"; Clear Completed is always shown and greyed out when it cannot be used, so the button bar keeps its width (D-018)
# v0.0.17: No empty strip above "Items: N": the box's own top space is its only distance to the border (D-018)
# v0.0.16: "Items: N" is text inside the list's border, above the list, like Done (D-018)
# v0.0.15: Every row has the height of a progress bar, so no row changes height during a run (D-018)
# v0.0.14: Length and Size are centered, their headers too (D-018)
# v0.0.13: The item list has its headers again; every column can be resized, the columns always fill the list's width, no horizontal
#          scroll bar, alternating row shading; the widths are saved (D-018)
# v0.0.12: The item list: mark, Length, the full path, Size that turns into the progress during a run, and ✕; Clear Completed; Start skips ✔ rows (D-018)
# v0.0.11: The progress bar has no box of its own; it sits in the list's column of the Items section, exactly as wide as the list
# v0.0.5: The project is called Chrono Thumbnails
# v0.0.8: The Done box has the width of the list, in its column
# v0.0.7: The Done box sits below the Items list (D-017)
# v0.0.6: Profiles, Environment and Settings on the left, three separate windows; no Quick Settings; the Add row below the list (D-017)
# v0.0.4: The layout of the reference program, with Options, Environment, the Done box, Items: N and the Quick Settings
# v0.0.3: Files and folders dropped on the window are added; a drop during a run is not taken
# v0.0.2: Every add reads its lengths to the end; separate selected rows move correctly; the chosen profile stays after editing
# v0.0.1: Initial

MARK, LENGTH, FILE, SIZE, REMOVE = range(ITEM_COLUMNS)  # as many as settings.json keeps widths for
PATH_ROLE = Qt.ItemDataRole.UserRole  # in the File column: the video's full path
SIZE_ROLE = Qt.ItemDataRole.UserRole + 1  # in the Size column: the size as text, shown again after a run
STATE_ROLE = Qt.ItemDataRole.UserRole + 2  # in the mark column: the row's RowState, never read back from what a cell shows (D-034)
LENGTH_ROLE = Qt.ItemDataRole.UserRole + 3  # in the Length column: True once the video's length was read, or found unreadable
UNKNOWN_SIZE = "?"  # the size of a web address until the server tells it (D-027)
PARALLEL_NARROWER_PX = 50  # Videos at the same time is this much narrower than Qt's own width, at 100 % (the owner's mock-up)


EDGE: int = 12  # between the window's edge and its content, at 100 % (the application requirements, 2.5)


class NarrowerSpinBox(QSpinBox):
    """A number box narrower than Qt makes it by PARALLEL_NARROWER_PX, at every scale."""

    @override
    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        return QSize(hint.width() - scaled_size(PARALLEL_NARROWER_PX), hint.height())

    @override
    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        return QSize(min(hint.width(), self.sizeHint().width()), hint.height())


class RowState(Enum):
    """Where a video of the list stands in the run (D-034): what the cells show follows it, and nothing reads the cells back."""
    IDLE = "idle"  # not in a run, or back as before it
    READY = "ready"  # in the run, not started yet
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


def row_state(item: QTreeWidgetItem) -> RowState:
    state = item.data(MARK, STATE_ROLE)
    return state if isinstance(state, RowState) else RowState.IDLE
DONE_MARK = "✔"
FAILED_MARK = "✘"
REMOVE_MARK = "✕"
READY = N_("Ready for processing")
SKIPPED = N_("Skipped: sheet exists")
CANCELLED = N_("Cancelled")
LIST_FILES = N_("Lists of videos (*.txt *.lst);;All files (*)")  # Import List and Export List (D-018 item 13)
FRAMES_FORMAT = N_("%v of %m frames, %p%")  # the progress of one video in its Size cell
DEFAULT_PROFILE = "Default"
DROP_MARK_PX = 2  # the border the list shows when a drag will be taken, at 100 %
LEAST_LENGTH_READERS = 2  # the lengths are read by at least two videos at a time, so the list fills while a run takes the rest
CLOSE_RUN_WAIT_SECONDS = 30  # at closing, how long the run is given to stop its ffmpeg calls
CLOSE_READERS_WAIT_SECONDS = 5  # and how long the readers of the lengths, together


def drop_mark() -> str:
    """The list shows that a drag will be taken: a border in the highlight colour, as wide as the UI scaling makes it (D-031)."""
    return f"QTreeWidget {{ border: {scaled_size(DROP_MARK_PX)}px solid palette(highlight); }}"


def is_completed(item: QTreeWidgetItem) -> bool:
    return row_state(item) is RowState.DONE


def size_text(size: int) -> str:
    return f"{size / 1024 ** 2:.1f} MB" if size >= 1024 ** 2 else f"{size / 1024:.0f} KB"


class PlainProgressText(QProxyStyle):
    """The system's own progress bar with its text drawn plainly in the normal text colour: past the middle Windows would draw
    centred text in the highlighted colour (white) with a shadow, and Linux in two colours."""

    @override
    def drawControl(self, element: QStyle.ControlElement, option: QStyleOption, painter: QPainter, widget: QWidget | None = None) -> None:
        if element == QStyle.ControlElement.CE_ProgressBarLabel and isinstance(widget, QProgressBar) and widget.isTextVisible():
            painter.save()  # the bar's own text, colour and rectangle: centred text has the whole bar as its place
            painter.setPen(widget.palette().color(QPalette.ColorRole.Text))
            painter.drawText(widget.rect(), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextSingleLine, widget.text())
            painter.restore()
            return
        super().drawControl(element, option, painter, widget)


_plain_progress_text: list[PlainProgressText] = []  # one for every bar, made once the application exists; a widget does not own its style


def centred_bar(bar: QProgressBar) -> QProgressBar:
    """The text on the bar, plain black from 0 to 100 % (D-018): centred, because Windows otherwise puts the text beside a shorter
    bar, and drawn by PlainProgressText, without the white or the shadow Windows gives it past the middle."""
    bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
    if not _plain_progress_text:  # around the style in use: without one Qt takes the system's native style (Windows: light only)
        style = QApplication.style()  # the program's own scaled layer over Fusion: a scaled layer of the bar's own (D-030, D-031)
        if isinstance(style, ScaledStyle):
            under: QStyle = ScaledStyle(QStyleFactory.create(style.baseStyle().name()))
        else:
            under = cast(QStyle, QStyleFactory.create(style.name()))
        _plain_progress_text.append(PlainProgressText(under))
    bar.setStyle(_plain_progress_text[0])
    return bar


LONGEST_ADDRESS: int = 100  # characters of a dropped address shown under the list: a longer one cannot wrap and would widen the window


def shortened(address: str) -> str:
    """A long address with its middle replaced by "…", so its start and end stay readable."""
    if len(address) <= LONGEST_ADDRESS:
        return address
    keep = LONGEST_ADDRESS - 1
    return address[:keep - keep // 3] + "…" + address[len(address) - keep // 3:]


def encoded(url: QUrl) -> str:
    """A dropped link as ffmpeg gets it: fully encoded, so a space is %20 (D-027)."""
    return bytes(url.toEncoded().data()).decode("utf-8", "replace")


def program_title() -> str:
    """The name with the version, as the title bar shows it: the version shows which code runs (PY-1)."""
    return f"Chrono Thumbnails {program_version()}".strip()


def _blank_pixmap(size: int, sharpness: float) -> QPixmap:
    """A clear square of size points at the screen's own number of dots per point, for a sign to be drawn on."""
    dots = max(1, round(size * max(sharpness, 1.0)))
    pixmap = QPixmap(dots, dots)
    pixmap.setDevicePixelRatio(dots / size)
    pixmap.fill(Qt.GlobalColor.transparent)
    return pixmap


def move_icon(upwards: bool, to_end: bool, colour: QColor, size: int = 14, sharpness: float = 1.0) -> QIcon:
    """The sign of one of the four move buttons: a triangle for one place, a triangle against a bar for the end of the list. It is
    drawn by the program, so no font decides whether the sign is there and how it looks (D-018 item 15). It is drawn at the
    screen's own number of dots per point, so it stays sharp on a screen that shows everything larger."""
    pixmap = _blank_pixmap(size, sharpness)
    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)  # the picture carries its dots per point, so the drawing below is in the sign's own measures
        thick = max(2, size // 7)
        top, bottom = 1.0, float(size - 1)
        if to_end:
            if upwards:
                painter.drawRect(QRect(1, 0, size - 2, thick))
                top = float(thick + 2)
            else:
                painter.drawRect(QRect(1, size - thick, size - 2, thick))
                bottom = float(size - thick - 2)
        point, base = (top, bottom) if upwards else (bottom, top)
        painter.drawPolygon(QPolygonF([QPointF(size / 2, point), QPointF(size - 2, base), QPointF(2.0, base)]))
    finally:
        painter.end()
    return QIcon(pixmap)


COGWHEEL: Path = Path(__file__).parent / "resources" / "icons" / "cogwheel.svg"
COGWHEEL_PAINT = "#000000"  # the one colour of the file, which the program replaces by the colour of the theme


def cogwheel_icon(colour: QColor, size: int = 16, sharpness: float = 1.0) -> QIcon:
    """The cogwheel beside the profile, from its own picture in one colour, painted in the given colour, so it follows a change of
    light or dark windows and looks off when its button is off (D-018 item 18). It is drawn at the screen's own number of dots per
    point, so it stays sharp on a screen that shows everything larger."""
    pixmap = _blank_pixmap(size, sharpness)
    picture = COGWHEEL.read_text(encoding="utf-8").replace(COGWHEEL_PAINT, colour.name())
    renderer = QSvgRenderer(QByteArray(picture.encode("utf-8")))
    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter, QRect(0, 0, size, size))
    finally:
        painter.end()
    return QIcon(pixmap)


def _button_air(layout: QBoxLayout, halves: int, across: bool) -> None:
    """Air between two sets of buttons, so many halves of a button's height, at every UI scaling (D-031)."""
    spacer = QSpacerItem(0, 0)
    layout.addSpacerItem(spacer)

    def apply() -> None:
        room = QPushButton().sizeHint().height() * halves // 2
        spacer.changeSize(room if across else 0, 0 if across else room,
                          QSizePolicy.Policy.Fixed if across else QSizePolicy.Policy.Minimum,
                          QSizePolicy.Policy.Minimum if across else QSizePolicy.Policy.Fixed)
        layout.invalidate()

    when_scaled(layout, apply)


class SortBy(Enum):
    """The two sorts of the file list (D-018 item 12)."""

    NAME = N_("Name")  # shown through _ (D-033)
    DATE = N_("Date")


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(program_title())  # the same as the display name, so the system adds nothing to it
        self.settings: Settings = load_settings()
        # the automatic check for updates, shortly after the start and then every hour (D-032); started once the window shows
        self.updates = Updates(self, lambda: self.settings.program.text("update_check"), self)
        self.about: CAboutBox | None = None
        apply_colours(self.settings.program.text("colour_scheme"))  # the saved choice of light or dark windows (D-017)
        self._run: BackgroundRun | None = None
        self._asking = False  # the Stop question stands: a run that takes over meanwhile starts held (D-018 item 15)
        self._length_runs: list[BackgroundRun] = []  # one per add; none stops another, so every added video gets its length
        self._items: dict[str, QTreeWidgetItem] = {}
        self._finished = 0
        self._results: dict[str, SheetResult] = {}  # the run's results by video, for Combine all files into one picture (D-027)
        self._combine: tuple[ProgramSettings, str] | None = None  # the run's settings and background colour, for Combine

        self.add_folders_button = QPushButton(_("Add Folders"))
        self.add_files_button = QPushButton(_("Add Files"))
        self.add_url_button = QPushButton(_("Add URL"))
        self.add_url_button.setToolTip(_("Add videos by web address (http, https, ftp, …), one per line"))

        self.progress = QProgressBar()
        centred_bar(self.progress)
        self.message = QLabel()
        self.message_lines: list[str] = []  # what the message under the list says, one line each (D-034)
        self.message.setWordWrap(True)
        self.done_label = QLabel(_("Progress"))
        self.items_label = QLabel(_("Items: 0"))  # at the right edge of the list, on the Progress line (D-018 item 16)
        done_line = QHBoxLayout()
        done_line.setContentsMargins(0, 0, 0, 0)
        done_line.addWidget(self.done_label)
        done_line.addStretch()
        done_line.addWidget(self.items_label)
        done_column = QVBoxLayout()  # no margins of its own, so the bar fills the list's column edge to edge
        done_column.setContentsMargins(0, 0, 0, 0)
        done_column.addLayout(done_line)
        done_column.addWidget(self.progress)
        done_column.addWidget(self.message)

        self.queue = QTreeWidget()
        self.queue.setHeaderLabels(["", _("Length"), _("File"), _("Size"), ""])
        for column in (LENGTH, SIZE):
            self.queue.headerItem().setTextAlignment(column, Qt.AlignmentFlag.AlignCenter)
        self.queue.setRootIsDecorated(False)
        self.queue.setAlternatingRowColors(True)
        self.queue.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)  # the columns always fill the width exactly
        self.queue.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._list_focus = self.queue.focusPolicy()  # the list's own, back after a run
        self.queue.setTextElideMode(Qt.TextElideMode.ElideMiddle)  # a long path keeps the file name in view
        metrics = self.queue.fontMetrics()
        header = self.queue.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)  # every column can be dragged wider or narrower
        own = {MARK: metrics.horizontalAdvance(DONE_MARK + FAILED_MARK) + scaled_size(12), LENGTH: metrics.horizontalAdvance("00:00:00") + scaled_size(24),
               # every text of its own the Size cell can show, in the language in use (D-034); a failure's reason is on hover
               SIZE: max(metrics.horizontalAdvance(text) for text in (_(READY), _(SKIPPED), _(CANCELLED),
                                                                      _(FRAMES_FORMAT).replace("%v", "9999").replace("%m", "9999").replace("%p", "100"))) + scaled_size(32),
               REMOVE: metrics.horizontalAdvance(REMOVE_MARK) + scaled_size(20)}
        saved = self.settings.item_columns
        for column, width in own.items():
            self.queue.setColumnWidth(column, scaled_size(saved[column]) if saved else width)
        self._fitting = False  # True while the program sets the widths, as setColumnWidth calls fit_columns again at once
        self._row_height = QProgressBar().sizeHint().height()  # every row as high as a row with its progress bar
        self._scale_was = program_scale()
        when_scaled(self, self._rescaled)  # the window keeps its size; what is in it follows the UI scaling (D-031)
        header.sectionResized.connect(self.fit_columns)
        self.queue.viewport().installEventFilter(self)
        self.top_button = QPushButton()  # the four move buttons stand above the list, left of the two sorts (D-018 item 15)
        self.top_button.setToolTip(_("Move the chosen videos to the top of the list"))
        self.up_button = QPushButton()
        self.up_button.setToolTip(_("Move the chosen videos one place up"))
        self.down_button = QPushButton()
        self.down_button.setToolTip(_("Move the chosen videos one place down"))
        self.bottom_button = QPushButton()
        self.bottom_button.setToolTip(_("Move the chosen videos to the bottom of the list"))
        for button in (self.top_button, self.up_button, self.down_button, self.bottom_button):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # as the sort buttons beside them, so Tab stays in the list and its buttons
        self.stop_button = QPushButton(_("Stop"))
        self.stop_button.setToolTip(_("Stop making sheets; the work waits while you are asked"))
        self.remove_button = QPushButton(_("Remove"))
        self.clear_button = QPushButton(_("Clear All"))
        self.clear_button.setToolTip(_("Remove every video from the list"))
        self.clear_completed_button = QPushButton(_("Clear Completed"))
        self.clear_completed_button.setToolTip(_("Remove the videos marked {mark}").format(mark=DONE_MARK))
        self.import_list_button = QPushButton(_("Import List"))
        self.import_list_button.setToolTip(_("Add the videos of a list file to this list"))
        self.export_list_button = QPushButton(_("Export List"))
        self.export_list_button.setToolTip(_("Write this list of videos to a file"))
        self.import_list_button.clicked.connect(self.import_list)
        self.export_list_button.clicked.connect(self.export_list)
        self.start_button = QPushButton(_("Start"))
        self.settings_button = QPushButton(_("Settings"))
        self.settings_button.setToolTip(_("The profiles, where the sheets go, and the program's own settings"))
        self.cogwheel_button = QPushButton()  # a second way to the Settings window, right beside the profile (D-018 item 18)
        self.cogwheel_button.setFlat(True)
        self.cogwheel_button.setToolTip(_("The profiles, where the sheets go, and the program's own settings"))  # as Settings
        self.cogwheel_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Tab reaches the Settings button already
        list_buttons = QVBoxLayout()  # Start and Stop first, then the three that change the list, then the two list files (D-018 item 15)
        groups = ((self.start_button, self.stop_button), (self.remove_button, self.clear_completed_button, self.clear_button))
        for number, group in enumerate(groups, 1):
            # Tab follows the order in which the buttons join the window, so it goes down the column too
            for button in group:
                list_buttons.addWidget(button)
            if number < len(groups):
                _button_air(list_buttons, 1, across=False)  # a little air between the groups
        _button_air(list_buttons, 3, across=False)  # Settings is no list button: more air above it (D-029)
        list_buttons.addWidget(self.settings_button)
        list_buttons.addStretch()
        self.items_box = QGroupBox()
        items_layout = QGridLayout(self.items_box)  # the progress bar shares the list's column, so both have the same width
        def box_margins() -> None:  # the margins of a layout inside a window; only the top one changes
            style = self.items_box.style()  # the box keeps a title's space free already
            items_layout.setContentsMargins(style.pixelMetric(QStyle.PixelMetric.PM_LayoutLeftMargin), 0,
                                            style.pixelMetric(QStyle.PixelMetric.PM_LayoutRightMargin),
                                            style.pixelMetric(QStyle.PixelMetric.PM_LayoutBottomMargin))

        when_scaled(items_layout, box_margins)
        self.sort_name_button = QPushButton()  # the two sorts of the list, small, at the right edge above it (D-018 item 12)
        self.sort_date_button = QPushButton()
        for button in (self.sort_name_button, self.sort_date_button):
            button.setCheckable(True)  # the sort in use stays on until it is turned off, so the button shows which sort is in use
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.sort_name_button.clicked.connect(lambda: self.sort_pressed(SortBy.NAME))
        self.sort_date_button.clicked.connect(lambda: self.sort_pressed(SortBy.DATE))
        self._sort: tuple[SortBy, bool] | None = None  # the sort in use and whether it goes up; None: the order they were added in
        self.profile_box = DropsDown()  # the profile of the run stands above the list, at the left (D-018 item 16)
        self.profile_box.setToolTip(_("The profile used for every video in the run"))
        when_scaled(self.profile_box, lambda: self.profile_box.setMinimumWidth(2 * self.profile_box.sizeHint().width()))  # twice as wide as it needs (D-018 item 16)
        items_line = QHBoxLayout()
        items_line.setContentsMargins(0, 0, 0, 0)
        items_line.addWidget(QLabel(_("Profile:")))
        items_line.addWidget(self.profile_box)

        def cogwheel_size() -> None:  # as tall as the profile beside it, and square
            height = self.profile_box.sizeHint().height()
            self.cogwheel_button.setFixedSize(height, height)
            self.cogwheel_button.setIconSize(QSize(height * 2 // 3, height * 2 // 3))

        when_scaled(self.cogwheel_button, cogwheel_size)
        items_line.addWidget(self.cogwheel_button)
        items_line.addStretch()
        for button in (self.top_button, self.up_button, self.down_button, self.bottom_button):
            items_line.addWidget(button)
        add_scaled_spacing(items_line, 16)  # the move buttons and the sorts are two sets: a gap tells them apart
        self.sort_label = QLabel(_("Sort:"))  # what the two buttons beside it are for (D-018 item 15)
        items_line.addWidget(self.sort_label)
        items_line.addWidget(self.sort_name_button)
        items_line.addWidget(self.sort_date_button)
        items_layout.addLayout(items_line, 0, 0)
        items_layout.addWidget(self.queue, 1, 0)
        items_layout.addLayout(list_buttons, 1, 1)
        items_layout.addLayout(done_column, 2, 0)

        bottom = QHBoxLayout()
        self.parallel_box = NarrowerSpinBox()
        self.parallel_box.setRange(1, QT_INT_LIMIT)  # the program forces no maximum of its own (OR-2, D-034); Qt holds no more
        self.parallel_box.setValue(self.settings.parallel_videos)
        # the number lives in the settings; the box shows it and changes it (D-034)
        self.parallel_box.valueChanged.connect(self.keep_parallel_videos)
        self.parallel_box.setToolTip(_("How many videos are worked on at the same time"))
        for widget in (self.add_folders_button, self.add_files_button, self.add_url_button):
            bottom.addWidget(widget)
        _button_air(bottom, 2, across=True)  # the videos and the list files are two sets, with air between them
        for widget in (self.import_list_button, self.export_list_button):
            bottom.addWidget(widget)
        bottom.addStretch()
        self.parallel_label = QLabel(_("Videos at the same time:"))
        for widget in (self.parallel_label, self.parallel_box):
            bottom.addWidget(widget)

        items_layout.addLayout(bottom, 3, 0)  # the row under the bar is as wide as the list, as the owner drew it
        main = QVBoxLayout()
        main.addWidget(self.items_box, 1)
        layout = QHBoxLayout()
        set_scaled_margins(layout, QMargins(EDGE, EDGE, EDGE, EDGE))  # the window keeps its size; the margin scales (5.2)
        layout.addLayout(main, 1)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.add_folders_button.clicked.connect(self.ask_folders)
        self.add_files_button.clicked.connect(self.ask_files)
        self.add_url_button.clicked.connect(self.ask_urls)
        self.remove_button.clicked.connect(self.remove_selected)
        self.clear_button.clicked.connect(self.clear_queue)
        self.clear_completed_button.clicked.connect(self.clear_completed)
        self.queue.itemClicked.connect(self.row_clicked)
        self.top_button.clicked.connect(lambda: self.move_to_end(upwards=True))
        self.up_button.clicked.connect(lambda: self.move_selected(-1))
        self.down_button.clicked.connect(lambda: self.move_selected(1))
        self.bottom_button.clicked.connect(lambda: self.move_to_end(upwards=False))
        self.settings_button.clicked.connect(lambda: self.edit_settings(GENERAL))
        self.cogwheel_button.clicked.connect(lambda: self.edit_settings(LAYOUT))  # the profile's own pages (D-030)
        self.start_button.clicked.connect(self.start)
        self.stop_button.clicked.connect(self.stop)
        self.queue.itemSelectionChanged.connect(self.update_buttons)
        self.setAcceptDrops(True)  # the list takes no drops of its own, so a drop anywhere in the window comes here

        self.fill_profiles(self.settings.last_profile)
        if self.settings.main_window_geometry:
            self.restoreGeometry(QByteArray.fromBase64(self.settings.main_window_geometry.encode()))
        else:
            self.resize(scaled_size(1200), scaled_size(700))
        self.add_shortcuts()
        self.show_move_buttons()
        self.show_sort_buttons()
        languageswitch.notifier().changed.connect(self.show_sort_buttons)  # the names it puts together itself (D-033)
        self.update_buttons()

    # --- profiles -----------------------------------------------------------------------------------------------------------------

    def fill_profiles(self, chosen: str) -> None:
        names = list_profiles()
        if not names:
            try:
                save_profile(Profile(DEFAULT_PROFILE))
            except OSError as error:
                self.show_message(_('The default profile could not be saved ({value}).').format(value=reason_of(error)))
            names = list_profiles() or [DEFAULT_PROFILE]
        self.profile_box.clear()
        self.profile_box.addItems(names)
        if chosen in names:
            self.profile_box.setCurrentText(chosen)

    def edit_settings(self, opening: str = GENERAL) -> None:
        """The one Settings window (D-029): it opens on the page asked for (D-030) and on the profile chosen here; that choice stays
        and follows a rename, and a deleted one gives the first."""
        window = SettingsWindow(self.profile_box.currentText(), self.settings, self, opening)
        window.exec()
        self.follow_shortcuts()  # the keys OK or Apply kept; Cancel gave the earlier ones back
        self.fill_profiles(window.followed or "")
        window.deleteLater()

    # --- the queue ----------------------------------------------------------------------------------------------------------------

    def ask_folders(self) -> None:
        folder, subfolders = ask_folder_and_subfolders(self, _("Add a folder"), self.settings.last_folder, self.settings.include_subfolders, "add_folder")
        if folder:  # a window left without a folder changes nothing, the tick box included (D-018 item 16)
            self.settings.include_subfolders = subfolders  # said in that window, kept for the next time
            try:
                save_settings(self.settings)  # written at once, so a program that is killed later still knows the answer
            except OSError as error:  # it holds for this run; the person is told it is not kept (D-034)
                self.show_message(_('The settings could not be written ({reason}).').format(reason=reason_of(error)))
        if folder:
            self.settings.last_folder = folder
            self.add_videos([], [Path(folder)])

    def ask_files(self) -> None:
        patterns = " ".join(f"*{suffix}" for suffix in sorted(self.video_extensions()))
        files = ask_open_files(self, _("Add videos"), self.settings.last_folder, _('Videos ({patterns});;All files (*)').format(patterns=patterns), "add_videos")
        if files:
            self.settings.last_folder = str(Path(files[0]).parent)
            self.add_videos([Path(name) for name in files if is_video_name(Path(name), self.video_extensions())], [])  # a file that is no video is left out silently (D-014)

    def ask_urls(self) -> None:
        """Add URL: one or more web addresses, one per line (D-027); a line that is no web address is named under the list."""
        text, accepted = ask_lines(self, _("Add URL"), _("Web addresses of videos, one per line (http, https, ftp, …):"), "add_url")
        if not accepted:
            return
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        addresses = [address for address in map(web_address, lines) if address is not None]
        problems: list[str] = [_('{address}: not a web address of a video').format(address=shortened(line)) for line in lines if web_address(line) is None]
        self.add_videos([], [], problems, addresses)

    def video_extensions(self) -> frozenset[str]:
        """The extensions ticked in the Video Extensions window (Environment), for Add Folders, Add Files and a drop (D-017)."""
        return chosen_extensions(self.settings.program.text("video_extensions"))

    def add_videos(self, files: list[Path], folders: list[Path], other_problems: list[str] | None = None,
                   addresses: list[WebAddress] | None = None) -> None:
        found = collect_videos(files, folders, self.settings.include_subfolders, self.video_extensions())
        added: list[Video] = []
        for video in [*found.videos, *(addresses or [])]:
            if str(video) in self._items:
                continue
            size = UNKNOWN_SIZE  # a web address's size is known once it is read, when the server tells it (D-027)
            if isinstance(video, Path):
                try:
                    size = size_text(video.stat().st_size)
                except OSError:
                    pass
            item = QTreeWidgetItem(["", "", str(video), size, REMOVE_MARK])
            item.setData(FILE, PATH_ROLE, str(video))
            item.setData(SIZE, SIZE_ROLE, size)
            item.setSizeHint(SIZE, QSize(0, self._row_height))
            for column in (MARK, LENGTH, SIZE):
                item.setTextAlignment(column, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(REMOVE, Qt.AlignmentFlag.AlignCenter)
            item.setToolTip(REMOVE, _("Remove this video from the list"))
            self.queue.addTopLevelItem(item)
            self._items[str(video)] = item
            added.append(video)
        if added and self._sort is not None:  # a file added while a sort is on drops into its place at once (D-018 item 12)
            self.sort_rows()
        self.show_message("\n".join([*(other_problems or []), *found.problems]))  # only real errors: a file that is no video is none
        self.read_lengths(added)
        self.update_buttons()

    def read_lengths(self, paths: list[Video]) -> None:
        if not paths:
            return

        def length(path: Video, cancelled: threading.Event, run: BackgroundRun) -> object:
            return probe_video(path)

        run = BackgroundRun(paths, length, max(LEAST_LENGTH_READERS, self.parallel_videos()))
        run.finished.connect(self.show_length)
        run.all_done.connect(lambda: self._length_runs.remove(run) if run in self._length_runs else None)
        self._length_runs.append(run)
        run.start()

    def show_length(self, path: str, value: object, error: str) -> None:
        item = self._items.get(path)
        if item is not None and not item.data(LENGTH, LENGTH_ROLE):
            item.setData(LENGTH, LENGTH_ROLE, True)
            item.setText(LENGTH, clock(value.duration_seconds) if isinstance(value, VideoInfo) else _("unreadable"))
            if not isinstance(value, VideoInfo) and error:
                item.setToolTip(LENGTH, error)  # ffprobe's own reason, on hover (D-034, the owner)
            if isinstance(value, VideoInfo) and value.file_size_bytes is not None and isinstance(video_of(path), WebAddress):
                size = size_text(value.file_size_bytes)  # the size the server told (D-027)
                unknown = item.data(SIZE, SIZE_ROLE) == UNKNOWN_SIZE
                item.setData(SIZE, SIZE_ROLE, size)
                if unknown and row_state(item) is RowState.IDLE:  # a cell that shows the size, not the run's word
                    item.setText(SIZE, size)

    def selected_rows(self) -> list[int]:
        return sorted(self.queue.indexOfTopLevelItem(item) for item in self.queue.selectedItems())

    def remove_rows(self, rows: list[int]) -> None:
        for row in sorted(rows, reverse=True):
            item = self.queue.takeTopLevelItem(row)
            if item is not None:
                path = str(item.data(FILE, PATH_ROLE))
                self._items.pop(path, None)
        self.update_buttons()

    def remove_selected(self) -> None:
        self.remove_rows(self.selected_rows())

    def row_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """The ✕ at the end of a row removes that row; during a run it does nothing, because a run's list is fixed."""
        if column == REMOVE and not self.running():
            self.remove_rows([self.queue.indexOfTopLevelItem(item)])

    def clear_completed(self) -> None:
        if not self.running():
            self.remove_rows([row for row, item in enumerate(self.queue_items()) if is_completed(item)])

    def clear_queue(self) -> None:
        self.queue.clear()
        self._items.clear()
        self.update_buttons()

    def add_shortcuts(self) -> None:
        """Esc stops, always (the application requirements 19.3.2); every other key is the one Settings > Keyboard shortcuts gives its
        action (D-039), by default those of the reference program (D-018 item 14)."""
        stop = QShortcut(QKeySequence(ESCAPE_KEY), self)
        stop.activated.connect(self.stop_button.click)
        self.shortcuts: list[QShortcut] = []
        self.follow_shortcuts()

    def follow_shortcuts(self) -> None:
        """The keys as the settings hold them now: after Settings closed, the keys OK or Apply kept."""
        # every key presses its own button, so a key can never do what the button cannot do at that moment (a run, for one)
        actions: dict[str, Callable[[], None]] = {
            "add_files": self.add_files_button.click, "add_folders": self.add_folders_button.click, "remove": self.remove_button.click,
            "clear": self.clear_button.click, "start": self.start_button.click, "settings": self.settings_button.click,
            "about": self.show_about}
        for shortcut in self.shortcuts:
            shortcut.setEnabled(False)
            shortcut.deleteLater()
        self.shortcuts = []
        for action, run in actions.items():
            for key in self.settings.shortcuts.get(action, []):
                shortcut = QShortcut(QKeySequence(key, QKeySequence.SequenceFormat.PortableText), self)
                shortcut.activated.connect(run)
                self.shortcuts.append(shortcut)

    def show_about(self) -> None:
        """The About window, CAboutBox (application requirements 16): one at a time, brought to the front when it is open already."""
        if self.about is None:
            self.about = about_box(self.updates, self)
            self.about.finished.connect(self._about_closed)
        self.about.show()
        self.about.raise_()
        self.about.activateWindow()

    def _about_closed(self) -> None:
        if self.about is not None:
            self.about.deleteLater()
        self.about = None

    def export_list(self) -> None:
        """Export List: every video of the list, one full path or web address per line, in a text file the person chooses, as the
        reference program writes it (D-018 item 13)."""
        start = str(Path(self.settings.last_folder) / "videos.txt") if self.settings.last_folder else "videos.txt"
        name = ask_save_file(self, _("Export the list of videos"), start, _(LIST_FILES), "export_list")
        if not name:
            return
        try:  # surrogateescape: a file name that is no proper text on this system is written as it stands
            Path(name).write_text("\n".join(str(path) for path in self.queued_paths()) + "\n", encoding="utf-8",
                                  errors="surrogateescape")
        except (OSError, ValueError) as error:
            self.show_message(_('The list could not be written ({value})').format(value=getattr(error, 'strerror', None) or error))
        else:
            self.show_message(_('List written: {name}').format(name=name))

    def import_list(self) -> None:
        """Import List: the videos of a list file are added to the list, as the reference program does; ones that are already in
        it are left out (D-018 item 13)."""
        name = ask_open_file(self, _("Import a list of videos"), self.settings.last_folder, _(LIST_FILES), "import_list")
        if not name:
            return
        try:  # utf-8-sig: a list written on Windows often starts with a byte order mark
            lines = Path(name).read_text(encoding="utf-8-sig", errors="surrogateescape").splitlines()
        except (OSError, ValueError) as error:
            self.show_message(_('The list could not be read ({value})').format(value=getattr(error, 'strerror', None) or error))
            return
        files: list[Path] = []
        addresses: list[WebAddress] = []
        problems: list[str] = []
        for line in lines:
            text = line.strip()
            if not text:
                continue
            address = web_address(text)
            if address is not None:
                addresses.append(address)
            elif Path(text).is_file():
                files.append(Path(text))
            else:
                problems.append(_('{shortened}: not found').format(shortened=shortened(text)))
        if not files and not addresses and not problems:
            self.show_message(_('{name} holds no videos').format(name=name))
            return
        self.add_videos(files, [], problems, addresses)

    def sort_pressed(self, sort: SortBy) -> None:
        """A sort button: up, then down, then off, as the owner asked (D-018 item 12). Another button starts at up."""
        if self._sort is None or self._sort[0] is not sort:
            self._sort = (sort, True)
        elif self._sort[1]:
            self._sort = (sort, False)
        else:
            self._sort = None
        self.sort_rows()
        self.show_sort_buttons()
        self.update_buttons()

    def _rescaled(self) -> None:
        """Another UI scaling: the window keeps its size, the columns of the list grow or shrink with the scale, the rows take the
        height of a row with its progress bar again, and the signs are drawn at their new size (D-031)."""
        ratio = program_scale() / self._scale_was
        self._scale_was = program_scale()
        self._row_height = QProgressBar().sizeHint().height()
        if ratio != 1:
            self._fitting = True  # True while the program sets the widths: setColumnWidth fires sectionResized at once
            for column in (MARK, LENGTH, SIZE, REMOVE):
                self.queue.setColumnWidth(column, round(self.queue.columnWidth(column) * ratio))
            self._fitting = False
            self.fit_columns()
            self.show_move_buttons()
            self.show_sort_buttons()  # their border and padding at the new scale
            for item in self.queue_items():
                item.setSizeHint(SIZE, QSize(0, self._row_height))
            self.queue.doItemsLayout()

    def show_move_buttons(self) -> None:
        """The four move buttons get their sign in the window's own text colour, so they follow a change of light or dark
        windows; a button that cannot be used gets its sign in the window's greyed text colour, so a button that is off also
        looks off (D-018 item 15)."""
        palette = self.palette()
        on_colour = palette.color(QPalette.ColorRole.ButtonText)
        off_colour = palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText)
        sharpness = self.devicePixelRatioF()
        for button, (upwards, to_end) in ((self.top_button, (True, True)), (self.up_button, (True, False)),
                                          (self.down_button, (False, False)), (self.bottom_button, (False, True))):
            button.setIcon(move_icon(upwards, to_end, on_colour if button.isEnabled() else off_colour, scaled_size(14), sharpness))
            button.setIconSize(QSize(scaled_size(14), scaled_size(14)))
        cogwheel = self.cogwheel_button  # the cogwheel too: in the text colour, greyed when it is off (D-018 item 18)
        cogwheel.setIcon(cogwheel_icon(on_colour if cogwheel.isEnabled() else off_colour, cogwheel.iconSize().width(), sharpness))

    def show_sort_buttons(self) -> None:
        """Each button shows its name and an arrow: up, down, or the double arrow when that sort is not in use (D-018 item 12)."""
        for sort, button in ((SortBy.NAME, self.sort_name_button), (SortBy.DATE, self.sort_date_button)):
            in_use = self._sort is not None and self._sort[0] is sort
            arrow = ("↑" if self._sort is not None and self._sort[1] else "↓") if in_use else "↕"
            button.setText(f"{_(sort.value)} {arrow}")
            button.setChecked(in_use)
            # the sort in use is drawn in the window's own selection colour, as the list draws a chosen row; the colours are read
            # again every time, so the buttons follow a change of light or dark windows at once (D-018 item 12)
            chosen = self.palette().color(QPalette.ColorRole.Highlight)
            chosen_text = self.palette().color(QPalette.ColorRole.HighlightedText)
            # both states are drawn here, for a style of its own lightens a colour it is only given to fill with, and a button
            # drawn in two ways would jump in size between them
            face, face_text = self.palette().color(QPalette.ColorRole.Button), self.palette().color(QPalette.ColorRole.ButtonText)
            dull = QPalette.ColorGroup.Disabled  # the colours the window itself uses for anything switched off
            off_face = self.palette().color(dull, QPalette.ColorRole.Button)
            off_text = self.palette().color(dull, QPalette.ColorRole.ButtonText)
            dull_chosen = self.palette().color(dull, QPalette.ColorRole.Highlight)
            off_chosen = dull_chosen if dull_chosen != chosen else faded(chosen)
            button.setStyleSheet(
                f"QPushButton {{ background-color: {face.name()}; color: {face_text.name()}; "
                f"border: {scaled_size(1)}px solid {face.darker(130).name()}; border-radius: {scaled_size(3)}px; "
                f"padding: {scaled_size(2)}px {scaled_size(8)}px; }}"
                f"QPushButton:hover {{ background-color: {face.lighter(115).name()}; }}"
                f"QPushButton:checked {{ background-color: {chosen.name()}; color: {chosen_text.name()}; "
                f"border-color: {chosen.darker(130).name()}; }}"
                # a style sheet draws a switched-off button as a live one, so the greyed-out look is named here as well: during
                # a run nothing can be sorted, and the buttons must show it
                f"QPushButton:disabled {{ background-color: {off_face.name()}; color: {off_text.name()}; "
                f"border-color: {off_face.darker(130).name()}; }}"
                f"QPushButton:checked:disabled {{ background-color: {off_chosen.name()}; color: {readable_on(off_chosen).name()}; "
                f"border-color: {off_chosen.darker(130).name()}; }}")
            button.setToolTip(_("Sort the list of files by name; press again to turn it around, and once more to use the order you added "
                                "them in") if sort is SortBy.NAME else
                              _("Sort the list of files by the file's date and time; press again to turn it around, and once more to use "
                                "the order you added them in"))

    @override
    def changeEvent(self, event: QEvent) -> None:
        """A change of light or dark windows: the sort buttons take the new selection colour (D-018 item 12) and the move buttons
        the new text colour (D-018 item 15)."""
        super().changeEvent(event)
        if event.type() is QEvent.Type.PaletteChange:
            self.show_move_buttons()
            self.show_sort_buttons()

    def sort_rows(self) -> None:
        """Puts the rows in the order of the sort in use; with no sort the order they were added in (D-018 item 12)."""
        order = self.queue_items()
        if self._sort is not None:
            sort, upwards = self._sort
            key = self.row_name if sort is SortBy.NAME else self.row_date
            order = sorted(order, key=key, reverse=not upwards)
        else:
            # the order the videos were added in, to go back to when no sort is on (D-018 item 12): _items keeps it, being a dict
            added = {path: place for place, path in enumerate(self._items)}
            order = sorted(order, key=lambda item: added[str(item.data(FILE, PATH_ROLE))])
        self._place_rows(order, [item.isSelected() for item in order])

    def _place_rows(self, order: list[QTreeWidgetItem], chosen: list[bool]) -> None:
        """Every row taken out and put back in this order, with these rows chosen."""
        # taking every row out and back fires itemSelectionChanged per row; the buttons are set once afterwards
        self.queue.blockSignals(True)
        while self.queue.topLevelItemCount():
            self.queue.takeTopLevelItem(0)
        self.queue.addTopLevelItems(order)
        for item, picked in zip(order, chosen, strict=True):
            item.setSelected(picked)
        self.queue.blockSignals(False)

    @staticmethod
    def row_name(item: QTreeWidgetItem) -> str:
        """A row's name for sorting: its path in small letters, so A and a stand together."""
        return str(item.data(FILE, PATH_ROLE)).lower()

    @staticmethod
    def row_date(item: QTreeWidgetItem) -> tuple[float, str]:
        """A row's date and time for sorting: the file's last change; a file that cannot be read, or a web address, comes last."""
        path = str(item.data(FILE, PATH_ROLE))
        try:
            return Path(path).stat().st_mtime, path.lower()
        except OSError:
            return float("inf"), path.lower()

    def put_rows(self, order: list[QTreeWidgetItem], chosen: list[bool]) -> None:
        """The list in this order, with these rows chosen. The rows that were moved are brought into view and the first of them
        becomes the current row, so a move in a long list never throws the person back to the top (D-018 item 15)."""
        if order == self.queue_items():
            return  # nothing moves: the list is left exactly as it is
        moved = [item for item, picked in zip(order, chosen, strict=True) if picked]
        self._place_rows(order, chosen)
        if moved:
            self.queue.setCurrentItem(moved[0], FILE, QItemSelectionModel.SelectionFlag.NoUpdate)
            self.queue.scrollToItem(moved[0])
        self.update_buttons()

    def move_selected(self, step: int) -> None:
        """Every selected row one place up (step -1) or down (step 1), unless the row next to it is selected and cannot move either."""
        order = self.queue_items()
        chosen = [item.isSelected() for item in order]
        indexes = range(1, len(order)) if step < 0 else range(len(order) - 2, -1, -1)
        for index in indexes:
            other = index + step
            if chosen[index] and not chosen[other]:
                order[index], order[other] = order[other], order[index]
                chosen[index], chosen[other] = chosen[other], chosen[index]
        self.put_rows(order, chosen)

    def move_to_end(self, upwards: bool) -> None:
        """Every chosen row to the top of the list (upwards) or to the bottom, keeping the order they stand in (D-018 item 15)."""
        standing = self.queue_items()
        chosen = [item for item in standing if item.isSelected()]
        rest = [item for item in standing if not item.isSelected()]
        order = chosen + rest if upwards else rest + chosen
        self.put_rows(order, [True] * len(chosen) + [False] * len(rest) if upwards else [False] * len(rest) + [True] * len(chosen))

    def fit_columns(self, changed: int = -1, old: int = 0, new: int = 0) -> None:
        """The File column takes the rest of the width, so the columns fill the list exactly. Dragging the edge between File and Size
        moves that edge: Size takes the difference. A column dragged so wide that File has no room left stops there."""
        if self._fitting:
            return
        self._fitting = True  # setColumnWidth fires sectionResized at once, which calls fit_columns again
        try:
            header = self.queue.header()
            smallest = header.minimumSectionSize()

            def others_width() -> int:
                return sum(self.queue.columnWidth(column) for column in range(self.queue.columnCount()) if column != FILE)

            if changed == FILE:
                self.queue.setColumnWidth(SIZE, max(smallest, self.queue.columnWidth(SIZE) - (new - old)))
            others = others_width()
            room = self.queue.viewport().width()
            too_wide = others + smallest - room
            if too_wide > 0 and changed not in (-1, FILE):
                self.queue.setColumnWidth(changed, max(smallest, self.queue.columnWidth(changed) - too_wide))
                others = others_width()
            self.queue.setColumnWidth(FILE, max(smallest, room - others))
        finally:
            self._fitting = False

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.queue.viewport() and event.type() == QEvent.Type.Resize:
            self.fit_columns()
        return super().eventFilter(watched, event)

    def queue_items(self) -> list[QTreeWidgetItem]:
        items = (self.queue.topLevelItem(row) for row in range(self.queue.topLevelItemCount()))
        return [item for item in items if item is not None]

    def queued_paths(self) -> list[Video]:
        return [video_of(str(item.data(FILE, PATH_ROLE))) for item in self.queue_items()]

    # --- dropping files and folders ------------------------------------------------------------------------------------------------

    def dropped_paths(self, event: QDragEnterEvent | QDropEvent) -> list[Path]:
        """The files and folders on this computer in a drag; empty during a run, because a run's queue is fixed."""
        if self.running() or not event.mimeData().hasUrls():
            return []
        return [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile() and url.toLocalFile()]

    def dropped_addresses(self, event: QDragEnterEvent | QDropEvent) -> list[WebAddress]:
        """The web links in a drag, added as videos by web address (D-027); empty during a run."""
        if self.running() or not event.mimeData().hasUrls():
            return []
        found = (web_address(encoded(url)) for url in event.mimeData().urls() if not url.isLocalFile())
        return [address for address in found if address is not None]

    def foreign_addresses(self, event: QDragEnterEvent | QDropEvent) -> list[str]:
        """The addresses in a drag that are no file or folder on this computer and no web link; empty during a run."""
        if self.running() or not event.mimeData().hasUrls():
            return []
        return [shortened(url.toDisplayString()) for url in event.mimeData().urls()
                if url.isLocalFile() and not url.toLocalFile() or not url.isLocalFile() and web_address(encoded(url)) is None]

    def show_drop_mark(self, shown: bool) -> None:
        self.queue.setStyleSheet(drop_mark() if shown else "")

    @override
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self.dropped_paths(event) or self.dropped_addresses(event) or self.foreign_addresses(event):  # an address that is no file
            # or web link is taken to say so (D-014)
            event.acceptProposedAction()
            self.show_drop_mark(True)
        else:
            event.ignore()

    @override
    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.show_drop_mark(False)

    @override
    def dropEvent(self, event: QDropEvent) -> None:
        self.show_drop_mark(False)
        paths = self.dropped_paths(event)
        addresses = self.dropped_addresses(event)
        foreign: list[str] = [_('{address}: not a file or folder on this computer').format(address=address) for address in self.foreign_addresses(event)]
        if not paths and not addresses and not foreign:
            event.ignore()
            return
        event.acceptProposedAction()
        folders = [path for path in paths if path.is_dir()]
        files = [path for path in paths if not path.is_dir() and is_video_name(path, self.video_extensions())]
        existing = next((path for path in paths if path.exists()), None)  # a missing file or a link to nowhere is no place to open next
        if existing is not None:
            self.settings.last_folder = str(existing if existing.is_dir() else existing.parent)
        self.add_videos(files, folders, foreign, addresses)  # a dropped file that is no video is left out silently, as in a folder

    # --- the run ------------------------------------------------------------------------------------------------------------------

    def keep_parallel_videos(self, value: int) -> None:
        self.settings.parallel_videos = value

    def parallel_videos(self) -> int:
        return self.settings.parallel_videos

    def running(self) -> bool:
        return self._run is not None

    def update_buttons(self) -> None:
        running = self.running()
        has_rows = self.queue.topLevelItemCount() > 0
        selected = bool(self.queue.selectedItems())
        completed = [is_completed(item) for item in self.queue_items()]
        for button, usable in ((self.add_folders_button, not running), (self.add_files_button, not running), (self.add_url_button, not running),
                               (self.remove_button, selected and not running), (self.clear_button, has_rows and not running),
                               (self.top_button, selected and not running and self._sort is None),
                               (self.up_button, selected and not running and self._sort is None),
                               (self.down_button, selected and not running and self._sort is None),
                               (self.bottom_button, selected and not running and self._sort is None),
                               # with no file in the list there is nothing to sort, so the whole sort line goes off (D-018 item 15)
                               (self.sort_name_button, has_rows and not running), (self.sort_date_button, has_rows and not running),
                               (self.sort_label, has_rows and not running),  # the word goes grey with the two buttons it belongs to
                               # the list can be written out while a run is going: it only reads the rows (D-018 item 15)
                               (self.import_list_button, not running), (self.export_list_button, has_rows),
                               (self.profile_box, not running), (self.settings_button, not running), (self.cogwheel_button, not running), (self.parallel_box, not running),
                               (self.clear_completed_button, any(completed) and not running),
                               (self.start_button, has_rows and not running), (self.stop_button, running)):
            button.setEnabled(usable)
        self.show_move_buttons()  # the signs are drawn again, so a button that just went off or on shows it (D-018 item 15)
        self.items_label.setText(_('Items: {topLevelItemCount}').format(topLevelItemCount=self.queue.topLevelItemCount()))

    def show_message(self, text: str) -> None:
        """The message under the list, in place of the one before."""
        self.message_lines = [line for line in text.splitlines() if line]
        self.message.setText("\n".join(self.message_lines))
        self.message.setVisible(bool(self.message_lines))

    def add_message(self, *lines: str) -> None:
        """Lines added under the message that stands, kept by the window, never read back from the label (D-034)."""
        self.show_message("\n".join([*self.message_lines, *lines]))

    def start(self) -> None:
        loaded = load_profile(self.profile_box.currentText())
        profile = loaded.profile
        program = ProgramSettings(dict(self.settings.program.values))  # a copy: the run keeps its settings while the window may change them
        later = not_yet_working(profile, program)
        if later:
            tell(self, _("Not available yet"),
                                    _("These settings take effect in a later version:\n\n{settings}\n\nChoose other settings in Profiles or "
                                      "Settings to make sheets now.").format(settings="\n".join(later)))
            return
        paths = self.queued_paths()  # every row, finished ones too: Clear Completed takes those out (D-018)
        self.show_message("\n".join(loaded.problems))

        if self.clean_orphans_first(profile, program, paths):  # Delete orphan Screenlists, in the background (D-026 item 10)
            return
        self.begin_run(profile, program, paths)

    def clean_orphans_first(self, profile: Profile, program: ProgramSettings, paths: list[Video]) -> bool:
        """Delete orphan Screenlists in the Output Folder (D-026 item 10): the output folder is gone through in the background, so
        a slow share never holds up the window; the videos start as soon as it is done. True when it started."""
        folder = orphan_folder(program)
        if folder is None:
            return False

        def clean(path: Video, cancelled: threading.Event, run: BackgroundRun) -> object:
            return delete_orphans(Path(str(path)), read_source, cancelled)

        self._run = self.taken_over(BackgroundRun([folder], clean, 1))
        self._run.finished.connect(self.orphans_cleaned)
        self._run.all_done.connect(lambda: self.orphans_done(profile, program, paths))
        self.done_label.setText(_("Progress: looking for sheets whose video is gone…"))
        self.update_buttons()
        self._run.start()
        return True

    def orphans_cleaned(self, path: str, value: object, error: str) -> None:
        """What the clean-up found, under the list; it never stops the run (OR-4)."""
        if error:
            self.add_message(_('The output folder could not be gone through ({error})').format(error=error))
            return
        if isinstance(value, tuple) and len(value) == 2:
            deleted, problems = value
            lines = [ngettext("Deleted {count} sheet whose video is gone", "Deleted {count} sheets whose video is gone",
                              len(deleted)).format(count=len(deleted))] if deleted else []
            if lines or problems:
                self.add_message(*lines, *problems)
        elif not isinstance(value, CancelledJob):
            raise TypeError(f"the clean-up gave {value!r}")  # a fault of the program: the clean-up gives its two lists or a cancel (D-034)

    def orphans_done(self, profile: Profile, program: ProgramSettings, paths: list[Video]) -> None:
        """The clean-up is over: the videos start, unless the person cancelled while it ran."""
        run, self._run = self._run, None
        self.done_label.setText(_("Progress"))
        if run is not None and run.cancelled.is_set():  # the rows were never made ready, so they are as they were (D-018)
            self.update_buttons()
            return
        self.begin_run(profile, program, paths)

    def begin_run(self, profile: Profile, program: ProgramSettings, paths: list[Video]) -> None:
        """The videos of this run, one job per video (D-011). The rows are made ready here, not at Start, so a cancel during the
        clean-up of the output folder leaves the marks of earlier runs as they were (D-018)."""
        for path in paths:
            item = self._items[str(path)]
            item.setText(MARK, "")
            item.setToolTip(MARK, "")
            item.setData(MARK, STATE_ROLE, RowState.READY)
            self.show_in_size_cell(item, _(READY))
        self._finished = 0
        self.progress.setRange(0, len(paths))
        self.progress.setValue(0)
        started = datetime.now()  # tells the videos of this run apart, so they share the folder of the run (D-026)
        self._results = {}
        self._combine = (program, profile.text("background_colour")) if program.flag("combine_on") else None

        def sheet(path: Video, cancelled: threading.Event, run: BackgroundRun) -> object:
            return make_sheet(path, profile, program, cancelled, lambda video, done, total: run.progress.emit(str(video), done, total),
                              run_started=started)

        self._run = self.taken_over(BackgroundRun(paths, sheet, self.parallel_videos()))
        self._run.started.connect(self.video_started)
        self._run.progress.connect(self.video_progress)
        self._run.finished.connect(self.video_finished)
        self._run.all_done.connect(self.run_finished)
        self.queue.clearSelection()  # during a run nothing can be done with a selection, and it would hide a row's progress (D-018)
        self.queue.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        selection = self.queue.selectionModel()
        if selection is not None:
            selection.clearCurrentIndex()  # no current-row frame either, which looks like a selection
        self.queue.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # without the keyboard focus, a clicked row gets no frame
        self.queue.clearFocus()
        self.update_buttons()
        self._run.start()

    def show_in_size_cell(self, item: QTreeWidgetItem, text: str, hover: str = "") -> None:
        """Text in the Size cell, in place of a progress bar."""
        self.queue.removeItemWidget(item, SIZE)
        item.setText(SIZE, text)
        item.setToolTip(SIZE, hover)

    def video_started(self, path: str) -> None:
        item = self._items.get(path)
        if item is not None:
            bar = QProgressBar()
            bar.setRange(0, 0)  # busy until the number of frames is known
            bar.setFormat(_(FRAMES_FORMAT))
            centred_bar(bar)
            item.setText(SIZE, "")
            self.queue.setItemWidget(item, SIZE, bar)
            self.queue.scrollToItem(item, QAbstractItemView.ScrollHint.EnsureVisible)  # the list follows the work (D-018)

    def video_progress(self, path: str, done: int, total: int) -> None:
        item = self._items.get(path)
        bar = self.queue.itemWidget(item, SIZE) if item is not None else None
        if isinstance(bar, QProgressBar):
            bar.setRange(0, total)
            bar.setValue(done)

    def video_finished(self, path: str, value: object, error: str) -> None:
        item = self._items.get(path)
        if item is not None:
            if isinstance(value, SheetResult):
                self._results[path] = value
                item.setData(MARK, STATE_ROLE, RowState.DONE)
                item.setText(MARK, DONE_MARK)
                item.setToolTip(MARK, "\n".join(value.notes))  # a problem that did not stop the video (D-026 item 9)
                if value.notes:  # one line per video under the list; every note in the mark's hover text
                    more = len(value.notes) - 1
                    first = ngettext("{note} (and {count} more)", "{note} (and {count} more)", more).format(note=value.notes[0], count=more) \
                        if more else value.notes[0]
                    self.add_message(first)
                self.show_in_size_cell(item, _(SKIPPED) if value.skipped else str(item.data(SIZE, SIZE_ROLE)),
                                       _('{output} already existed').format(output=value.output) if value.skipped
                                       else "\n".join(str(output) for output in value.outputs or (value.output,)))
            elif isinstance(value, CancelledJob):
                item.setData(MARK, STATE_ROLE, RowState.CANCELLED)
                self.show_in_size_cell(item, _(CANCELLED))
            else:
                item.setData(MARK, STATE_ROLE, RowState.FAILED)
                item.setText(MARK, FAILED_MARK)
                item.setToolTip(MARK, error)
                self.show_in_size_cell(item, _('Failed: {error}').format(error=error), error)
        self._finished += 1
        self.progress.setValue(self._finished)
        self.update_buttons()

    def combine_after_run(self) -> bool:
        """Combine all files into one picture (D-027): after a run that was not cancelled, the sheets it saved, and those it skipped
        as existing, in the list's order, combined in the background; the window stays as in a run until it is done. True when it
        started."""
        run, combine = self._run, self._combine
        self._combine = None
        if run is None or combine is None or run.cancelled.is_set():
            return False
        results = [self._results[path] for path in map(str, self.queued_paths()) if path in self._results]
        sheets = [sheet for result in results for sheet in (result.outputs or (result.output,))]  # a skipped video's too (D-027)
        if not sheets:
            return False
        program, background = combine
        folder_name = combined_name(self.queued_paths()[0], sheets)

        def combined(folder: Video, cancelled: threading.Event, run: BackgroundRun) -> object:
            return combine_sheets(sheets, program, background, folder_name, cancelled)

        self._run = self.taken_over(BackgroundRun([sheets[0].parent], combined, 1))
        self._run.finished.connect(self.combine_finished)
        self._run.all_done.connect(self.run_finished)
        self.done_label.setText(_("Progress: combining the sheets into one picture…"))
        self._run.start()
        return True

    def combine_finished(self, folder: str, value: object, error: str) -> None:
        """Where the combined picture went, or why it could not be made, under the list (D-014 item 6, D-027)."""
        if isinstance(value, list):
            self.add_message(_("Combined picture: {files}").format(files=", ".join(map(str, value))))
        elif not isinstance(value, CancelledJob):
            self.add_message(_('Combine all files into one picture: {error}').format(error=error))

    def run_finished(self) -> None:
        if self.combine_after_run():
            return
        self.done_label.setText(_("Progress"))
        self._run = None
        self.queue.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.queue.setFocusPolicy(self._list_focus)
        self.show_sizes_again()
        self.update_buttons()

    def show_sizes_again(self) -> None:
        """A video a cancel kept from starting is back as before the Start: its size in the Size cell (D-018)."""
        for item in self.queue_items():
            if row_state(item) is RowState.READY or self.queue.itemWidget(item, SIZE) is not None:
                item.setData(MARK, STATE_ROLE, RowState.IDLE)
                self.show_in_size_cell(item, str(item.data(SIZE, SIZE_ROLE)))

    def taken_over(self, run: BackgroundRun) -> BackgroundRun:
        """The window's new run. While the Stop question stands it starts held, so the work that takes over from a run that just
        ended — the videos after the orphan scan, Combine after the videos — waits for the answer too (D-018 item 15)."""
        if self._asking:
            run.hold()
        return run

    def ask_to_abort(self, run: BackgroundRun) -> bool:
        """Holds the run and asks whether to throw it away; True when the person answered Yes, abort. Stop asks this, and so
        does the window's own cross while a run is going, so the two can never drift apart (D-018 item 15)."""
        run.hold()  # no new frame and no new video starts while the question stands
        question = CMessageBox(CMessageBox.Icon.Question, _("Stop"), _("Are you sure you want to abort the running process?"), parent=self)
        abort = question.addButton(_("Yes, abort"), CMessageBox.ButtonRole.DestructiveRole)
        go_on = question.addButton(_("Continue processing"), CMessageBox.ButtonRole.RejectRole)
        question.setDefaultButton(go_on)  # Esc and the question's own cross answer with this one, so a stray key throws nothing away
        question.setEscapeButton(go_on)
        fixed_dialog(question)
        self._asking = True  # a run that takes over while the question stands starts held as well
        try:
            question.exec()
        finally:
            self._asking = False
        # the question has its own event loop, so the run may have ended and been taken over meanwhile: the orphan scan by the
        # videos, the videos by Combine. The answer is about the work as a whole, so it holds for the run that is going now too
        running_now = [one for one in (run, self._run) if one is not None]
        if question.clickedButton() is not abort:
            for one in running_now:
                one.go()
            return False
        for one in running_now:
            one.cancel()
        return True

    def stop(self) -> None:
        """Stop: the run is held at once and the person is asked whether to throw it away. Continue processing lets it go on
        where it stands; Yes, abort ends it as Cancel did (D-018 item 15)."""
        run = self._run
        if run is None:
            return
        if self.ask_to_abort(run):
            self.stop_button.setEnabled(False)

    def come_forward(self) -> None:
        """Another start of Chrono Thumbnails: this window comes to the front instead (D-019)."""
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()

    # --- closing ------------------------------------------------------------------------------------------------------------------

    def stop_for_leaving(self) -> None:
        """An update or a factory reset ends the program (D-032): a busy run is stopped without the question of Stop, its ffmpeg
        processes with it, and the window closes as it always does, keeping its places and settings."""
        if self._run is not None:
            self._run.cancel()
        self.close()

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        # the same question as Stop, and the run is held while it stands: closing is the only way out, so a stray key must never
        # throw a run away. A run that was already thrown away is not asked about again: it is on its way out (D-018 item 15)
        if self._run is not None and not self._run.cancelled.is_set():
            # Continue processing keeps the program open, unless the run ended by itself while the question stood: then there is
            # nothing left to go on with and the window simply closes (D-018 item 15)
            if not self.ask_to_abort(self._run) and self._run is not None:
                event.ignore()
                return
        if self._run is not None:
            self._run.wait(CLOSE_RUN_WAIT_SECONDS)
        readers = list(self._length_runs)  # a copy: a reader that ends takes itself out of the list while this runs
        for run in readers:
            run.cancel()  # the readers of the lengths are stopped and given a moment together, so none of them is still
        deadline = time.monotonic() + CLOSE_READERS_WAIT_SECONDS  # running when the program goes away and its windows are gone (P13)
        for run in readers:
            run.wait(max(0.0, deadline - time.monotonic()))
        self.settings.last_profile = self.profile_box.currentText()
        self.settings.main_window_geometry = bytes(self.saveGeometry().toBase64().data()).decode()
        # kept at 100 %, so another UI scaling opens them as wide for its text (D-031)
        self.settings.item_columns = [round(self.queue.columnWidth(column) * 100 / program_scale()) for column in range(self.queue.columnCount())]
        try:
            save_settings(self.settings)
        except OSError as error:  # closing never fails on them, but the person is told what is not kept (D-034)
            warn(self, _("Settings"), _('The settings could not be written ({reason}); the window sizes and the last profile are not '
                                        'kept.').format(reason=reason_of(error)))
        event.accept()
