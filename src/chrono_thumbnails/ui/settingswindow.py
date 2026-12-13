"""The one Settings window (decision D-029): a sidebar of ten fixed items on the left, the page on the right. General comes first
(D-030); Profiles holds the five parts of a profile, in the order a sheet is made; General, Files, Extra files and Program are the same
for every profile. The profile row at the
top of the profile pages chooses the profile those pages edit and holds its actions; the drawing pane at their right shows the sheet
of the profile at once, as numbered rectangles. OK and Apply keep every change of every page and every profile; Cancel keeps none."""
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, override, runtime_checkable

from PySide6.QtCore import QByteArray, QEvent, QKeyCombination, QMargins, QObject, QPoint, QSize, QSizeF, Qt, QTimer
from PySide6.QtGui import QAction, QGuiApplication, QKeyEvent, QKeySequence, QShortcut, QPainter, QPaintEvent, QPalette, QPixmap, QResizeEvent, QScreen, QShowEvent
from PySide6.QtWidgets import (QAbstractSpinBox, QApplication, QComboBox, QDialog, QDialogButtonBox, QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QMenu, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
                               QStyle, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from chrono_thumbnails.config.fields import BY_KEY, FIELDS, GENERAL, KEYBOARD, MATRIX_GROUPS, MOMENTS, PROFILE_PAGES, SHARED_PAGES, TABS, FieldValue, default_of
from chrono_thumbnails.config.shortcuts import default_shortcuts
from chrono_thumbnails.config.profile import (SUFFIX, Profile, ProfileFileError, delete_profile, export_path, export_profile, file_of,
                                              import_profile, list_profiles, load_profile, profile_from_json, reason_of, rename_profile,
                                              save_profile, valid_name, windows_name_problem)
from chrono_thumbnails.config.settings import Settings, save_settings
from chrono_thumbnails.core.language import N_, _
from chrono_thumbnails.core.videonames import KNOWN_EXTENSIONS
from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.ui import languageswitch
from chrono_thumbnails.ui.colours import apply_colours, button_icon, forget_theme_of_this_run, theme_of_this_run
from chrono_thumbnails.ui.leaving import leave
from chrono_thumbnails.ui.programscale import program_scale, scaled_size, set_program_scale, usable_scale, when_scaled
from chrono_thumbnails.ui.scaledsizes import (LARGEST_PART_OF_SCREEN, add_scaled_spacing, set_scaled_fixed_width, set_scaled_margins, set_scaled_minimum_width,
                                              set_scaled_spacing)
from chrono_thumbnails.ui.scaledstyle import headed_group, scale_factor
from chrono_thumbnails.ui.optionwindows import INSIDE_FRAME, PAGE_WIDTH, FieldEditor, group_box, groups_of, show_idle, show_what_applies
from chrono_thumbnails.ui.ownwindows import (Choice, DropsDown, ask_open_file, ask_save_file, ask_text, ask_yes_no, choose, in_system_order,
                                             tell)
from chrono_thumbnails.ui.runner import BackgroundRun
from chrono_thumbnails.ui.sheetjob import Sheet, make_sheet_image, not_yet_working
from chrono_thumbnails.ui.updatewindows import Updates
from chrono_thumbnails.ui.windowplace import fixed_dialog, remember_place
from chrono_thumbnails.ui.themes import colour
from chrono_thumbnails.ui.shortcutpage import ShortcutPage
from chrono_thumbnails.ui.sketchpane import (HANDLE_WIDTH, LEAST_WIDTH, OWN_WIDTH, STRIP_WIDTH, PaneSplitter, PaneStrip, RoundButton, SketchPane,
                                             draw_dots, draw_info)

# --- Version ------------------------------------------------------------
__version__ = "settingswindow.py 3.1.158"

# --- Version history ----------------------------------------------------
# v3.1.158: The section Keyboard shortcuts; Ctrl+B for the drawing, PgUp and PgDn for the sections, as that section sets them (D-039)
# v3.1.156: The strip stays while the pane is open and a click on it closes the pane; it is no longer dragged (the owner)
# v3.1.155: As the application requirements 4.3: 18 pixels from a frame to the next heading, Factory reset a Settings group; the least
#           inside 760 wide and as high as General needs, so the sidebar ends level with its last frame (the owner)
# v3.1.151: Started with --dark or --light, Theme shows that theme; Cancel keeps it; OK without touching Theme keeps the stored one
# v3.1.149: The Factory reset warning of the requirements: its text, Reset at the left and Cancel at the right, no line about a run
# v3.1.147: Check Now and Delete All Settings in title case; Restore Defaults on General gives the computer's language (D-037)
# v3.1.146: Titled "Chrono Thumbnails - Settings", a window with minimize and maximize; OK, Apply and Cancel in the system's order and
#           none of them the default, so Enter never presses OK; Cancel, Esc and the cross ask about unsaved changes; the Restore
#           defaults question of the requirements (D-037)
# v3.0.145: Closed with the pane open before any width was kept, the pane keeps the width it was given (Q256)
# v3.0.142: PAGE_WIDTH lives in optionwindows, where a group judges whether its answers fit beside their label
# v3.0.140: The word of Delete takes its red from the theme table (D-036)
# v3.0.136: The window's least and first size is its inside, 720 x 550, the title bar and frame on top; exactly 24 above the buttons,
#           the message beside them one line; a frame without side borders counts as known (the owner)
# v3.0.135: One rule: the pane on screen widens the window by its width, the pane gone narrows it again, for whatever reason, a
#           switch of page and a drag on the strip included; the window's size is kept without the pane (the owner)
# v3.0.134: Opening the pane widens the window by the pane's width and closing it narrows the window by that width again, on its
#           screen; the More menu opens to the left of its button (the owner)
# v3.0.133: A change of the UI scaling scales the size it asked for, not one a least width forced, so Cancel gives the size of before in every language (D-034)
# v3.0.132: The info button answers clicks only; the pane's allow_preview and show_progress; _keep_pane_width; comments (D-034)
# v3.0.131: Plain reasons; an imported profile under a new name is checked again under that name; the sidebar as wide as its names need, at least 160; a profile name by the Windows rules on Windows (D-034)
# v3.0.130: The Settings window keeps its place under a fixed key, the old title key read once; the Preview window remembers its place; every message is a dialog box of a fixed size (D-034)
# v2.0.125: A sidebar row is known by its page, not by its translated words, so every page opens in every language
# v2.0.121: Language first on General, shown at once and put back by Cancel; every text in the chosen language (D-033)
# v2.0.120: Check now beside Check for updates, and Factory reset, on General (D-032)
# v2.0.119: The least height gives way to the screen, and a window grown past the screen's bottom moves up onto it (Q227)
# v2.0.118: UI Scaling on General, shown at once and put back by Cancel as Theme is; the window scales with it (D-031)
# v2.0.117: Up from Layout reaches General; Apply is grey while nothing differs from what was last kept (the owner)
# v2.0.116: General first in the sidebar, above Profiles, with Theme; the window opens on the page it is asked for (D-030)
# v2.0.113: The page place is at least 515 pixels wide, so Mosaic fits (the owner)
# v2.0.109: A pane dragged shut opens again while the mouse is held and closes when it is let go; the page place at least
#           500 pixels wide (the owner)
# v2.0.108: The page place is at least 520 pixels wide (the owner)
# v2.0.107: The page place is at least 560 pixels wide, no longer 700 (the owner)
# v2.0.105: The page place is at least 700 pixels wide; opening the pane widens the window by what is missing; extra width
#           goes to the open pane, else to the page; the first size is the least with the pane open
# v2.0.103: The preview's progress and failure stand in the drawing pane; OK is the only button that can be the default; the
#           place of the layout type's group is as wide as the chosen type
# v2.0.102: The place of the layout type's group is as high as the chosen type's group, so a page scrolls only when it must;
#           Tiles in one column
# v2.0.101: At least 780 x 580 and first 1080 x 580, title bar and frame included; a page that does not fit scrolls; the
#           sidebar is 160 pixels wide and ends level with the pages, above the buttons; the header text box keeps its height
# v2.0.100: Initial: the one Settings window in the place of the Profiles, Environment and Settings windows (D-029)

TITLE = N_("Settings")
WINDOW_TITLE = N_("{program} - Settings")  # the program's name stays as it is in every language (APPLICATION-REQUIREMENTS 1)
PROGRAM = "Chrono Thumbnails"
PLACE = "settings_window"  # the key of its place in settings.json, the same in every language (D-034)
OLD_PLACE = "Settings"  # the key up to 2.0.125: its title
PREVIEW_PLACE = "preview"
PANE_PLACE = "settings_window_pane"  # the width the kept size of the Settings window gives the pane, so it opens right on every page
PREVIEW_WIDEST, PREVIEW_HIGHEST = 1600, 1000  # pixels at 100 %: the preview first opens no larger than this
PREVIEW_SIDE_ROOM, PREVIEW_TOP_ROOM = 40, 100  # around the picture: the scroll bar and margins, the button and title
NAMES_WIDTH = 200  # pixels at 100 %: the least width of the list of profile names
PROFILES = N_("Profiles")  # the sidebar item above the five parts of a profile; a click on it shows the first part (D-029)
PAGE_ROLE = Qt.ItemDataRole.UserRole  # where a sidebar row keeps the page it opens: its words change with the language (2.0.125)
EDGE = 12  # between the window's edge and what is in it (APPLICATION-REQUIREMENTS 2.5)
BESIDE_SIDEBAR = 18  # between the sidebar and the page
ABOVE_BUTTONS = 24  # above the row of buttons at the bottom
BETWEEN_BUTTONS = 6
MESSAGE_LINES = 1  # the message beside the buttons keeps room for one line, no higher than the buttons, so the space above them
# stays exactly ABOVE_BUTTONS; a longer message shows in full in its hover (the owner, 3.0.136)
SIDEBAR_WIDTH = 160  # pixels at 100 % scaling (the owner, 2.0.101); wider only when a page's name needs it (D-034)
SIDEBAR_AIR = 12  # pixels at 100 %: room after the longest name, so it never touches the edge
# The inside of the window, without the title bar and frame the desktop draws around it: the part the program controls (the owner,
# 3.0.136). The window first opens this large and is never smaller; wider where its parts need it, the open pane on a profile page.
LEAST_INSIDE_WIDTH = 760  # the owner, 3.1.155; the least height is worked out from the General page (least_inside_height)
BETWEEN_GROUPS = 18  # pixels at 100 % from the bottom of a frame to the next heading (application requirements 4.3 B)
# the keys of the buttons of the questions this window asks (choose)
RESTORE, CANCEL, DISCARD, SAVE = "restore", "cancel", "discard", "save"
THEME_KEY = "colour_scheme"


UPDATES_GROUP = N_("Check for updates")  # its group on General (D-032)
CHECK_NOW_TEXT = N_("Check Now")
FACTORY_RESET = N_("Factory reset")
FACTORY_RESET_BUTTON = N_("Delete All Settings")
FACTORY_RESET_HOVER = N_("Deletes every profile, every setting and every window size and position, and starts the program again")
FACTORY_RESET_TEXT = N_("Every profile, template and setting will be deleted. Backup your data first if you want to keep them. A factory "
                        "reset cannot be undone.")  # APPLICATION-REQUIREMENTS 12.1, word for word (D-037)
FACTORY_RESET_RESET = N_("Reset")
RESET = "reset"


@dataclass
class Visited:
    """A profile the window has shown: as it is being changed, its values as last written (so Apply knows what differs), and what
    loading it reported (D-034)."""
    profile: Profile
    kept: dict[str, FieldValue]
    problems: str = ""


@runtime_checkable
class LeavesWhileRunning(Protocol):
    """The main window as the factory reset and the updates see it (D-032)."""

    def running(self) -> bool: ...

    def stop_for_leaving(self) -> None: ...


def _show_language(value: FieldValue) -> None:
    application = QApplication.instance()
    if isinstance(application, QApplication):
        languageswitch.switch(application, str(value))


# the settings every window shows the moment they change, each with the way it shows (D-030, D-031, D-033): one table, so a setting
# named here always has its way and none is listed without one (D-034)
_AT_ONCE: dict[str, Callable[[FieldValue], None]] = {"language": _show_language, "colour_scheme": lambda value: apply_colours(str(value)),
                                                     "ui_scale": lambda value: set_program_scale(usable_scale(value))}
AT_ONCE: tuple[str, ...] = tuple(_AT_ONCE)


def show_at_once(key: str, value: FieldValue) -> None:
    """Language, Theme and UI Scaling show in every window the moment they change; Cancel puts back the ones in use before. Any
    other setting shows when the window is closed with OK, so it passes through here unchanged."""
    show = _AT_ONCE.get(key)
    if show is not None:
        show(value)


class PreviewDialog(QDialog):
    """The real sheet of one video, made with the settings as they stand."""

    def __init__(self, sheet: Sheet, title: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle(_('Preview: {title}').format(title=title))
        grid = sheet.layout.grid
        label = QLabel()
        label.setPixmap(QPixmap.fromImage(sheet.image))
        scroll = QScrollArea()
        scroll.setWidget(label)
        details = QLabel(_('Grid {columns} x {rows}, thumbnails {thumbnail_width} x {thumbnail_height}, sheet {width} x {height} pixels').format(columns=grid.columns, rows=grid.rows, thumbnail_width=grid.thumbnail_width, thumbnail_height=grid.thumbnail_height, width=sheet.image.width(), height=sheet.image.height()))
        close = QPushButton(_("Close"))
        button_icon(close, QStyle.StandardPixmap.SP_DialogCloseButton)  # on Linux the program's own icon, on Windows none (D-030)
        close.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        layout.addWidget(details)
        layout.addWidget(scroll)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self.resize(min(scaled_size(PREVIEW_WIDEST), sheet.image.width() + scaled_size(PREVIEW_SIDE_ROOM)),
                    min(scaled_size(PREVIEW_HIGHEST), sheet.image.height() + scaled_size(PREVIEW_TOP_ROOM)))
        remember_place(self, PREVIEW_PLACE)  # that size the first time; then where it was left (D-034)


def _tool(text: str, tip: str) -> QToolButton:
    button = QToolButton()
    button.setText(text)
    button.setToolTip(tip)
    button.setAutoRaise(False)
    return button


class SettingsWindow(QDialog):
    def __init__(self, chosen: str, settings: Settings, parent: QWidget | None = None, opening: str = PROFILE_PAGES[0]) -> None:
        """Opens on the page named by opening: the Settings button opens General, the cogwheel Layout (D-030)."""
        super().__init__(parent)
        # a window, never a dialog box: minimize, maximize and close (APPLICATION-REQUIREMENTS 2.2, D-037)
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowSystemMenuHint
                            | Qt.WindowType.WindowMinMaxButtonsHint | Qt.WindowType.WindowCloseButtonHint)
        self.setWindowTitle(_(WINDOW_TITLE).format(program=PROGRAM))
        self.settings = settings
        # Check now asks the main window's checks, so an update found offers itself once; alone (as in a test) it has its own (D-032)
        updates = getattr(parent, "updates", None)
        self.updates: Updates = updates if isinstance(updates, Updates) else Updates(
            None, lambda: self.settings.program.text("update_check"), self)
        self.followed: str | None = chosen  # the main window's profile under its current name; None once it is deleted
        self.kept_program: dict[str, FieldValue] = dict(settings.program.values)  # as at the last Apply, for Cancel
        self.kept_shortcuts = _copied(settings.shortcuts)  # the keys as at the last Apply: Cancel gives them back, they work here (D-039)
        self.theme_chosen = False  # a theme chosen in this window, which takes the place of the one --dark or --light started with
        self.visited: dict[str, Visited] = {}  # every profile visited, by its name: one record, so its parts come and go together
        self.changed: set[str] = set()  # the profiles with changes that OK or Apply writes
        self.profile: Profile | None = None
        self._preview: BackgroundRun | None = None
        self.last_preview: PreviewDialog | None = None
        self._placed = False
        self._pane_short = 0  # what the screen could not give when the pane appeared, so its going gives back only what was grown
        self._pane_coming: int | None = None  # the width the pane is opened at while it appears; None: the width it was left at
        # the window's width while the pane is not on screen: the pane adds its width to that. Qt widens the window to the least
        # width of a profile page before the pane on it appears, so the width of that moment is not the one to add to
        self._width_without: int | None = None
        self._normal_given = 0  # the width the window's normal size gives the pane; a maximized window keeps its normal size
        self.editors: dict[str, FieldEditor] = {}
        languageswitch.notifier().changed.connect(self.refresh)  # the hover texts it puts together itself, in the new language (D-033)

        # the sidebar: ten fixed items, always open, one click each (D-029); General first, above Profiles (D-030)
        self.sidebar = QTreeWidget()
        self.sidebar.setHeaderHidden(True)
        self.sidebar.setRootIsDecorated(False)
        self.sidebar.setItemsExpandable(False)
        self.sidebar.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.items: dict[str, QTreeWidgetItem] = {GENERAL: QTreeWidgetItem([_(GENERAL)])}
        self.sidebar.addTopLevelItem(self.items[GENERAL])
        top = QTreeWidgetItem([_(PROFILES)])
        self.sidebar.addTopLevelItem(top)
        self.items[PROFILES] = top
        for page in PROFILE_PAGES:
            self.items[page] = QTreeWidgetItem(top, [_(page)])
        for page in SHARED_PAGES:
            if page != GENERAL:
                self.items[page] = QTreeWidgetItem([_(page)])
                self.sidebar.addTopLevelItem(self.items[page])
        for page, item in self.items.items():  # a row is known by its page, never by the words it shows (2.0.125)
            item.setData(0, PAGE_ROLE, page)
        self.sidebar.expandAll()

        # the pages
        self.pages: dict[str, QWidget] = {}
        self.scrolls: dict[str, QScrollArea] = {}  # the place of each profile page, which scrolls when the page does not fit
        self.matrix_boxes: dict[str, QWidget] = {}
        self.matrix_stack = ChosenStack()  # the groups of the three layout types in one place, as high as the chosen one (2.0.102)
        self.profile_stack = QStackedWidget()
        for page in PROFILE_PAGES:
            self.pages[page] = self._page(page)
            self.scrolls[page] = _scrolling(self.pages[page])
            self.profile_stack.addWidget(self.scrolls[page])
        self.page_places: list[QWidget] = [self.profile_stack]  # each at least PAGE_WIDTH wide, unless the screen is narrower
        self.shared_stack = QStackedWidget()
        for page in SHARED_PAGES:
            self.pages[page] = self._page(page)
            holder = QWidget()
            holding = QVBoxLayout(holder)
            set_scaled_margins(holding, QMargins(0, 0, EDGE, 0))  # the window's margin on the right, which the profile pages give to the strip
            shared = _scrolling(self.pages[page])
            self.page_places.append(shared)
            holding.addWidget(shared)
            self.shared_stack.addWidget(holder)
        for place in self.page_places:
            set_scaled_minimum_width(place, PAGE_WIDTH)

        # the profile row (D-029)
        self.names = DropsDown()
        self.profile_names: list[str] = []  # the profiles the list holds (D-034)
        set_scaled_minimum_width(self.names, NAMES_WIDTH)
        self.names.setToolTip(_("The profile the pages under Profiles show and change"))
        self.new_button = _tool("+", _("New profile, with the defaults"))
        self.rename_button = _tool("✎", _("Rename the profile"))
        self.delete_button = _tool("✕", _("Delete the profile"))
        self.delete_button.setStyleSheet(f"QToolButton {{ color: {colour('danger').name()}; }} QToolButton:disabled {{ color: palette(placeholder-text); }}")
        self.info_button = RoundButton(draw_info, _("Show or hide the drawing of the sheet"))
        self.info_button.setCheckable(True)
        self.more_button = RoundButton(draw_dots, _("More"))
        self.more_menu = QMenu(self)
        self.save_as_action = QAction(_("Save as…"), self)
        self.import_action = QAction(_("Import…"), self)
        self.export_action = QAction(_("Export…"), self)
        for action in (self.save_as_action, self.import_action, self.export_action):
            self.more_menu.addAction(action)
        row = QHBoxLayout()
        set_scaled_margins(row, QMargins(0, 0, EDGE, 0))
        set_scaled_spacing(row, BETWEEN_BUTTONS)
        row.addWidget(QLabel(_("Profile:")))
        row.addWidget(self.names)
        for button in (self.new_button, self.rename_button, self.delete_button):
            row.addWidget(button)
        row.addStretch()
        row.addWidget(self.info_button)
        row.addWidget(self.more_button)

        # the drawing pane and its handle (D-029)
        self.pane = SketchPane(settings.sketch_seconds, settings.sketch_shape)
        set_scaled_minimum_width(self.pane, LEAST_WIDTH)
        self.splitter = PaneSplitter()
        self.splitter.addWidget(self.profile_stack)
        self.splitter.addWidget(self.pane)
        self.splitter.setCollapsible(0, False)
        self.splitter.setCollapsible(1, True)  # dragged past its least width, the pane closes
        self.splitter.setStretchFactor(0, 0)  # a wider or narrower window changes the open pane, the page only when it is closed
        self.splitter.setStretchFactor(1, 1)  # or at its least (the owner, 2.0.105)
        self.strip = PaneStrip()  # in the window's right margin, right of the pages or of the open pane (the owner, 3.1.156)
        work = QHBoxLayout()
        work.setContentsMargins(0, 0, 0, 0)
        work.setSpacing(0)
        work.addWidget(self.splitter, 1)
        work.addWidget(self.strip)
        profile_area = QWidget()
        area = QVBoxLayout(profile_area)
        area.setContentsMargins(0, 0, 0, 0)
        set_scaled_spacing(area, EDGE)
        area.addLayout(row)
        area.addLayout(work, 1)

        self.area = ChosenStack()  # as wide as the part that shows: the open pane counts on the profile pages only (2.0.105)
        self.area.addWidget(profile_area)
        self.area.addWidget(self.shared_stack)

        # the bottom row (APPLICATION-REQUIREMENTS 2.5)
        self.defaults_button = QPushButton(_("Restore Defaults"))
        self.message = OneLine()
        when_scaled(self.message, lambda: self.message.setFixedHeight(MESSAGE_LINES * self.message.fontMetrics().lineSpacing()))
        self.message.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.ok_button = QPushButton(_("OK"))
        self.apply_button = QPushButton(_("Apply"))
        self.cancel_button = QPushButton(_("Cancel"))
        self.show_button_icons()
        bottom = QHBoxLayout()
        set_scaled_margins(bottom, QMargins(0, 0, EDGE, 0))
        set_scaled_spacing(bottom, BETWEEN_BUTTONS)
        bottom.addWidget(self.defaults_button, 0, Qt.AlignmentFlag.AlignBottom)
        add_scaled_spacing(bottom, EDGE)
        bottom.addWidget(self.message, 1, Qt.AlignmentFlag.AlignVCenter)
        role = QDialogButtonBox.ButtonRole
        for button in in_system_order(((self.ok_button, role.AcceptRole), (self.apply_button, role.ApplyRole),
                                       (self.cancel_button, role.RejectRole))):
            bottom.addWidget(button, 0, Qt.AlignmentFlag.AlignBottom)

        self.bottom_row = bottom
        layout = QGridLayout(self)  # the sidebar beside the pages only: it ends level with them, above the buttons (2.0.101)
        self.grid = layout
        set_scaled_margins(layout, QMargins(EDGE, EDGE, 0, EDGE))  # the right margin is the pages' own, so the closed pane's strip can lie in it

        def spaced() -> None:
            layout.setHorizontalSpacing(scaled_size(BESIDE_SIDEBAR))
            layout.setVerticalSpacing(scaled_size(ABOVE_BUTTONS))

        when_scaled(layout, spaced)
        layout.addWidget(self.sidebar, 0, 0)
        layout.addWidget(self.area, 0, 1)
        layout.addLayout(bottom, 1, 1)
        for button in self.findChildren(QPushButton):  # no button is the default: Enter never presses OK (APPLICATION-REQUIREMENTS 5.3 rule 5)
            button.setAutoDefault(False)
        layout.setRowStretch(0, 1)
        layout.setColumnStretch(1, 1)

        self.sidebar.currentItemChanged.connect(self.item_chosen)
        self.sidebar.installEventFilter(self)  # Up from Layout (2.0.117)
        self.pane.installEventFilter(self)  # the pane appearing and going widens and narrows the window (the owner, 3.0.135)
        self.names.currentTextChanged.connect(self.switch_to)
        self.new_button.clicked.connect(self.new_profile)
        self.rename_button.clicked.connect(self.rename_current)
        self.delete_button.clicked.connect(self.delete_current)
        self.more_button.clicked.connect(self.show_more)
        self.save_as_action.triggered.connect(self.save_as)
        self.import_action.triggered.connect(self.import_file)
        self.export_action.triggered.connect(self.export_file)
        self.info_button.clicked.connect(self.info_toggled)  # only a click of the person: setChecked by the program fires nothing
        self.splitter.splitterMoved.connect(self.handle_moved)
        self.splitter.let_go.connect(self.handle_let_go)
        self.strip.clicked.connect(self.strip_clicked)
        self.pane.sample_changed.connect(self.sample_changed)
        self.pane.preview_asked.connect(self.ask_preview)
        self.defaults_button.clicked.connect(self.restore_defaults)
        self.ok_button.clicked.connect(self.ok)
        self.apply_button.clicked.connect(self.apply)
        self.cancel_button.clicked.connect(self.reject)

        for key, editor in self.editors.items():
            if BY_KEY[key].program:
                editor.show(self.current(key))
        self.fill_names(chosen)
        # what loading the settings reported, and what loading the profile shown first reported: neither hides the other (D-034)
        first = self.visited[self.profile.name].problems if self.profile is not None else ""
        self.say("\n".join(line for line in [*settings.problems, first] if line))
        self._fit_sidebar()
        # after a change of the scale its rows measure themselves in the new font only once Qt has handled the style change that
        # the scale posts, so the width is taken then; measured at once it took the rows of the scale before (D-034)
        when_scaled(self.sidebar, lambda: QTimer.singleShot(0, self.sidebar, self._fit_sidebar))
        languageswitch.notifier().changed.connect(self._fit_sidebar)
        self.sidebar.setCurrentItem(self.items.get(opening, self.items[PROFILE_PAGES[0]]))
        if settings.sketch_open:
            self.open_pane(self.pane_width())
        else:
            self.close_pane()
        self._asked_size: QSize | None = None  # the size the last change of the UI scaling asked for, before any least width
        self._held_size = QSize()  # the size the window took from that change
        self._scale_was = program_scale()
        self._closing = False  # Cancel puts the scale back while the window closes: then it takes its size at once (D-031)
        when_scaled(self, self._rescaled)
        self.own_shortcuts: list[QShortcut] = []
        self.follow_shortcuts()
        # a number box or a dropdown keeps a key of its own that is also a key of this window (D-039): Qt asks the widget with the
        # focus first, so the whole program's events are looked at, by a filter of its own that sees nothing else
        self.key_keeper = _KeyKeeper(self)
        application = QApplication.instance()
        if application is not None:
            application.installEventFilter(self.key_keeper)

    def _rescaled(self) -> None:
        """Another UI scaling while the window is open: the window grows or shrinks with it, as every window but the main window
        does, and stays on its screen; the pane keeps its width at 100 % (D-031)."""
        ratio = program_scale() / self._scale_was
        self._scale_was = program_scale()
        if ratio == 1 or not self.isVisible() or self.isMaximized():
            return
        # scaled from the size the scaling asked for, not from the size the window's least width forced on it: in a language with
        # longer words a smaller scale is held wider, and that extra width would otherwise come back larger with each scale (D-034)
        # it counts only while the window still has the size the scaling gave it: after any other change of size (the pane, the
        # person, the screen) the size of now is the start
        asked = self._asked_size if self._asked_size is not None and self.size() == self._held_size else self.size()
        wanted = QSize(round(asked.width() * ratio), round(asked.height() * ratio))
        if self._closing:  # its place is kept right after this, as large as it is at the scale that stays
            self.resize(wanted)
            return

        def fit() -> None:  # after every part has measured itself in the new scale
            self._sizes(False)
            screen = (QSizeF(self.screen().availableGeometry().size()) * LARGEST_PART_OF_SCREEN).toSize()
            self._asked_size = wanted.boundedTo(screen)
            self.resize(self._asked_size)
            self._held_size = self.size()  # as the least width let it be
            if self.pane.isVisible():
                self.open_pane(self.pane_width())
            self._wide_enough()

        QTimer.singleShot(0, self, fit)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Up on Layout goes to General: Profiles above it sends the choice straight back to Layout, so the key would never pass it
        (the owner, 2.0.117). Down from General passes Profiles by itself."""
        if watched is self.pane and event.type() in (QEvent.Type.Show, QEvent.Type.Hide):  # the one rule of the pane (3.0.135)
            if event.type() == QEvent.Type.Show:
                self.pane_appeared()
            else:
                self.pane_went()
            return False
        if (watched is self.sidebar and event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent)
                and event.key() == Qt.Key.Key_Up and event.modifiers() == Qt.KeyboardModifier.NoModifier
                and self.sidebar.currentItem() is self.items[PROFILE_PAGES[0]]):
            self.sidebar.setCurrentItem(self.items[GENERAL])
            return True
        return super().eventFilter(watched, event)

    def show_button_icons(self) -> None:
        """OK and Apply the tick, Cancel the stop sign: on Linux the program's own, in the theme of the windows; on Windows none (D-030)."""
        for button, which in ((self.ok_button, QStyle.StandardPixmap.SP_DialogOkButton),
                              (self.apply_button, QStyle.StandardPixmap.SP_DialogApplyButton),
                              (self.cancel_button, QStyle.StandardPixmap.SP_DialogCancelButton)):
            button_icon(button, which)

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() is QEvent.Type.PaletteChange:
            self.show_button_icons()  # another theme: the icons of the other set (D-030)

    # --- building -----------------------------------------------------------------------------------------------------------------

    def _page(self, page: str) -> QWidget:
        """A page: its groups from top to bottom (2.0.102); a Layout page shows only the chosen type's group under the sheet size."""
        groups = groups_of(FIELDS, page)
        boxes: dict[str, QWidget] = {title: group_box(title, specs, self.editors, self.field_changed, self.current)
                                     for title, specs in groups.items()}
        types = [title for title in MATRIX_GROUPS.values() if title in boxes]
        if types:  # switching the type swaps its group at the bottom of the page, so nothing above it moves (D-029, 2.0.102)
            for mode, title in MATRIX_GROUPS.items():
                holder = QWidget()  # the group keeps its own height at the top of the place
                holding = QVBoxLayout(holder)
                holding.setContentsMargins(0, 0, 0, 0)
                holding.addWidget(boxes.pop(title))
                holding.addStretch(1)
                self.matrix_boxes[mode] = holder
                self.matrix_stack.addWidget(holder)
            boxes[types[0]] = self.matrix_stack
        if page == KEYBOARD:  # one list of its own, in the place that scrolls (D-039)
            self.shortcut_page = ShortcutPage(self.settings.shortcuts, self.update_buttons)
            return self.shortcut_page
        if page == GENERAL:
            self._check_now(boxes)
            boxes[FACTORY_RESET] = self._factory_reset_box()
        widget = QWidget()
        column = QVBoxLayout(widget)
        column.setContentsMargins(0, 0, 0, 0)
        set_scaled_spacing(column, BETWEEN_GROUPS)
        for box in boxes.values():
            column.addWidget(box)
        column.addStretch(1)  # the groups keep their own height; the room left over stays below them
        return widget

    def _check_now(self, boxes: dict[str, QWidget]) -> None:
        """[Check Now] after the list of Check for updates, and the answer of the check beside it (D-032)."""
        box = boxes.get(UPDATES_GROUP)
        editor = self.editors.get("update_check")
        lines = box.layout() if box is not None else None
        if editor is None or lines is None:
            return
        for index in range(lines.count()):
            item = lines.itemAt(index)
            line = item.layout() if item is not None else None
            if isinstance(line, QHBoxLayout) and line.indexOf(editor.widget) >= 0:
                self.check_now_button = QPushButton(_(CHECK_NOW_TEXT))
                self.check_now_button.setAutoDefault(False)
                self.check_now_button.clicked.connect(self.updates.check_now)
                self.check_answer = QLabel("")
                self.check_answer.setTextFormat(Qt.TextFormat.PlainText)
                self.check_answer.setWordWrap(True)
                place = line.indexOf(editor.widget) + 1
                line.insertWidget(place, self.check_now_button)
                line.insertWidget(place + 1, self.check_answer, 1)
                self.updates.answered.connect(self.check_answer.setText)
                return

    def _factory_reset_box(self) -> QWidget:
        """Factory reset under its own heading, as on Chrono IP Scanner's General page (D-032)."""
        box = QGroupBox(_(FACTORY_RESET))
        headed_group(box)
        line = QHBoxLayout(box)
        set_scaled_margins(line, QMargins(INSIDE_FRAME, INSIDE_FRAME, INSIDE_FRAME, INSIDE_FRAME))
        self.factory_reset_button = QPushButton(_(FACTORY_RESET_BUTTON))
        self.factory_reset_button.setAutoDefault(False)
        self.factory_reset_button.setToolTip(_(FACTORY_RESET_HOVER))
        self.factory_reset_button.clicked.connect(self.factory_reset)
        line.addWidget(self.factory_reset_button)
        line.addStretch(1)
        return box

    def factory_reset(self) -> None:
        """A warning first, Reset at the left and Cancel, the default, at the right; Reset deletes every setting and starts the program
        again, with no further question (APPLICATION-REQUIREMENTS 12.1, D-037)."""
        main_window = self.parentWidget()
        if choose(self, QStyle.StandardPixmap.SP_MessageBoxWarning, _(FACTORY_RESET), _(FACTORY_RESET_TEXT),
                  (Choice(RESET, _(FACTORY_RESET_RESET)),),
                  (Choice(CANCEL, _("Cancel"), QStyle.StandardPixmap.SP_DialogCancelButton),), CANCEL, CANCEL) != RESET:
            return
        leave(main_window if isinstance(main_window, LeavesWhileRunning) else None, factory_reset=True)

    # --- the values ---------------------------------------------------------------------------------------------------------------

    def current(self, key: str) -> FieldValue:
        """The value shown: started with --dark or --light, Theme shows the theme in use, while the stored one stays (D-037)."""
        if key == THEME_KEY and not self.theme_chosen and (this_run := theme_of_this_run()) is not None:
            return this_run
        if BY_KEY[key].program:
            return self.settings.program.values[key]
        return self.profile.values[key] if self.profile is not None else default_of(BY_KEY[key])

    def field_changed(self, key: str, value: FieldValue) -> None:
        spec = BY_KEY[key]
        if key == THEME_KEY:
            self.theme_chosen = True
        if spec.program:
            try:
                self.settings.program.set(key, value)
            except ValueError:
                self.say(_("This value cannot be used; the setting keeps its previous value."))
                return
            show_at_once(key, value)  # Cancel puts it back
        elif self.profile is not None:
            self.profile.set(key, value)
            self.changed.add(self.profile.name)
        self.refresh()

    def refresh(self) -> None:
        """What depends on the values: the box of the chosen answer, the greyed settings, the type's group and the drawing."""
        show_what_applies(self.editors, self.current)
        show_idle(self.editors, self.current)
        self.matrix_stack.setCurrentWidget(self.matrix_boxes[str(self.current("grid_mode"))])  # every type has its group (D-034)
        self.update_buttons()
        self.draw()

    def draw(self) -> None:
        if self.pane.isVisible():
            self.pane.draw(self.profile, self.page() == MOMENTS)

    def say(self, message: str) -> None:
        """A message beside the buttons, on one line; what does not fit ends in "…" and is in full on hover."""
        self.message.setText(message)
        self.message.setToolTip(message)

    # --- the sidebar --------------------------------------------------------------------------------------------------------------

    def page(self) -> str:
        item = self.sidebar.currentItem()
        return str(item.data(0, PAGE_ROLE)) if item is not None else PROFILE_PAGES[0]

    def item_chosen(self, item: QTreeWidgetItem | None, previous: QTreeWidgetItem | None) -> None:
        if item is None:
            return
        if item is self.items[PROFILES]:  # Profiles shows its first part, which is lit (D-029)
            # later, because Qt selects the pressed row after this signal, which would undo a change made now
            QTimer.singleShot(0, self, lambda: self.sidebar.setCurrentItem(self.items[PROFILE_PAGES[0]]))
            return
        page = str(item.data(0, PAGE_ROLE))
        if page in PROFILE_PAGES:
            self.area.setCurrentIndex(0)
            self.profile_stack.setCurrentWidget(self.scrolls[page])
        else:
            self.area.setCurrentIndex(1)
            self.shared_stack.setCurrentIndex(SHARED_PAGES.index(page))
        self._wide_enough()  # back on a profile page with the pane open, the window may grow, and stays on its screen
        self.draw()

    # --- the profiles -------------------------------------------------------------------------------------------------------------

    def fill_names(self, chosen: str) -> None:
        names = list_profiles()
        self.profile_names = names  # what the list holds, kept here: never counted from the widget (D-034)
        # refilling passes through other names; switch_to must not load each; the chosen one is shown once below
        self.names.blockSignals(True)
        self.names.clear()
        self.names.addItems(names)
        self.names.blockSignals(False)
        target = chosen if chosen in names else (names[0] if names else "")
        if target:
            self.names.setCurrentText(target)
            self.show_profile(target)
        else:
            self.profile = None
            self.refresh()

    def show_profile(self, name: str) -> None:
        if name not in self.visited:
            loaded = load_profile(name)
            self.visited[name] = Visited(loaded.profile, dict(loaded.profile.values), "\n".join(loaded.problems))
        self.profile = self.visited[name].profile
        for key, editor in self.editors.items():
            if not BY_KEY[key].program:
                editor.show(self.profile.values[key])
        self.say(self.visited[name].problems)
        self.refresh()

    def switch_to(self, name: str) -> None:
        """Another profile in the row: the changes of the one before stay, kept by OK or Apply (D-029)."""
        if name and (self.profile is None or name != self.profile.name):
            self.show_profile(name)

    def ask_name(self, title: str, start: str, label: str | None = None, own: str = "") -> str | None:
        """A name for a profile, asked until it can be used; `own` is the name of the profile being renamed, which may stay or
        change only its case."""
        while True:
            name, accepted = ask_text(self, title, _("Profile name:") if label is None else label, start)
            if not accepted:
                return None
            if own and name.casefold() == own.casefold():
                return name
            if not valid_name(name):
                tell(self, title, windows_name_problem(name)
                     or _("A profile name cannot be empty, start or end with a space, start with a dot, or hold a slash."))
            elif file_of(name).exists():
                tell(self, title, _('A profile named {name} already exists.').format(name=name))
            else:
                return name
            start = name

    def _create(self, profile: Profile, title: str) -> bool:
        try:
            save_profile(profile)
        except (OSError, ValueError) as error:
            tell(self, title, _('The profile could not be saved ({reason}).').format(reason=reason_of(error)))
            return False
        self.visited[profile.name] = Visited(profile, dict(profile.values))  # new: no problems of a profile that had its name before
        self.fill_names(profile.name)
        return True

    def new_profile(self) -> None:
        name = self.ask_name(_("New profile"), "")
        if name is not None:
            self._create(Profile(name), _("New profile"))

    def save_as(self) -> None:
        """A copy of the profile as shown, under a new name, written at once; the profile it came from is as it was saved."""
        if self.profile is None:
            return
        original = self.profile.name
        name = self.ask_name(_("Save the profile as"), _('{original} copy').format(original=original))
        if name is not None and self._create(self.profile.copy(name), _("Save the profile as")):
            self.visited.pop(original, None)
            self.changed.discard(original)
            self.update_buttons()

    def rename_current(self) -> None:
        if self.profile is None:
            return
        old = self.profile.name
        name = self.ask_name(_("Rename profile"), old, own=old)
        if name is None or name == old:
            return
        try:
            rename_profile(old, name)
        except (OSError, ValueError) as error:
            tell(self, _("Rename profile"), _('The profile could not be renamed ({reason}).').format(reason=reason_of(error)))
            return
        visited = self.visited.pop(old)
        visited.profile.name = name
        self.visited[name] = visited
        if old in self.changed:
            self.changed.discard(old)
            self.changed.add(name)
        if self.followed == old:
            self.followed = name
        self.fill_names(name)

    def delete_current(self) -> None:
        if self.profile is None or len(self.profile_names) < 2:
            return
        name = self.profile.name
        if not ask_yes_no(self, _("Delete profile"), _('Delete the profile {name}?').format(name=name)):
            return
        try:
            delete_profile(name)
        except OSError as error:
            tell(self, _("Delete profile"), _('The profile could not be deleted ({reason}).').format(reason=reason_of(error)))
            return
        self.visited.pop(name, None)
        self.changed.discard(name)
        if self.followed == name:
            self.followed = None
        self.profile = None
        self.fill_names("")

    def import_file(self) -> None:
        """A profile file the person chooses, checked as a loaded profile; a name that exists is asked again (D-027)."""
        chosen = ask_open_file(self, _("Import a profile"), self.settings.last_folder, _('Profiles (*{SUFFIX});;All files (*)').format(SUFFIX=SUFFIX), "import_profile")
        if not chosen:
            return
        try:
            text = Path(chosen).read_text(encoding="utf-8")
            loaded = import_profile(text, Path(chosen).name)
        except ProfileFileError as error:
            tell(self, _("Import profile"), _('{chosen} could not be imported: {error}.').format(chosen=chosen, error=error))
            return
        except (OSError, UnicodeDecodeError) as error:
            tell(self, _("Import profile"), _('{chosen} could not be read ({reason}).').format(chosen=chosen, reason=reason_of(error)))
            return
        profile = loaded.profile
        if file_of(profile.name).exists():
            name = self.ask_name(_("Import profile"), profile.name, _('A profile named {name} already exists. Name of the imported profile:').format(name=profile.name))
            if name is None:
                return
            loaded = profile_from_json(name, text)  # checked again under its new name, so every problem line names it (D-034)
            profile = loaded.profile
        if self._create(profile, _("Import profile")):
            self.say("\n".join(loaded.problems))

    def export_file(self) -> None:
        """The profile as shown, kept or not, to a profile file the person chooses (D-027)."""
        if self.profile is None:
            return
        start = str(Path(self.settings.last_folder) / (self.profile.name + SUFFIX)) if self.settings.last_folder else self.profile.name + SUFFIX
        chosen = ask_save_file(self, _("Export the profile"), start, _('Profiles (*{SUFFIX})').format(SUFFIX=SUFFIX), "export_profile", SUFFIX.removeprefix("."))
        if not chosen:
            return
        path = export_path(chosen)
        try:
            export_profile(self.profile, path)
        except OSError as error:
            tell(self, _("Export profile"), _('The profile could not be written to {path} ({reason}).').format(path=path, reason=reason_of(error)))

    def show_more(self) -> None:
        # to the left of the button, its right edge under the button's, so it opens inside the window (the owner, 3.0.134)
        corner = self.more_button.mapToGlobal(QPoint(self.more_button.width(), self.more_button.height()))
        self.more_menu.popup(QPoint(corner.x() - self.more_menu.sizeHint().width(), corner.y()))

    def update_buttons(self) -> None:
        has = self.profile is not None
        for widget in (self.rename_button, self.save_as_action, self.export_action, self.pane, *(self.pages[page] for page in PROFILE_PAGES)):
            widget.setEnabled(has)
        self.delete_button.setEnabled(has and len(self.profile_names) > 1)
        self.delete_button.setToolTip(_("Delete the profile") if len(self.profile_names) > 1 else _("The last profile cannot be deleted"))
        self.pane.allow_preview(has and self._preview is None)
        self.apply_button.setEnabled(self.pending())

    def pending(self) -> bool:
        """Whether anything differs from what was last kept: a setting of the program, or a value of a visited profile. A change put
        back to the value it had is no change (the owner, 2.0.117)."""
        if self.settings.program.values != self.kept_program or self.settings.shortcuts != self.kept_shortcuts:
            return True
        return any(name in self.visited and self.visited[name].profile.values != self.visited[name].kept for name in self.changed)

    # --- the drawing pane ---------------------------------------------------------------------------------------------------------

    def open_pane(self, width: int) -> None:
        """The pane open at this width, at least its least one; the strip stays right of it, its triangle pointing left."""
        width = max(scaled_size(LEAST_WIDTH), width)
        self.strip.show_pane_open(True)
        self._pane_coming = width
        self.pane.show()  # appearing, it widens the window: pane_appeared
        self._pane_coming = None
        self._wide_enough()
        total = max(1, sum(self.splitter.sizes()) or self.splitter.width())
        width = max(scaled_size(LEAST_WIDTH), min(width, total - self.profile_stack.minimumWidth()))  # the page keeps its least width
        self.splitter.setSizes([max(1, total - width), width])
        self.info_button.setChecked(True)
        self.settings.sketch_open = True
        self.draw()

    def _wide_enough(self) -> None:
        """A window too narrow for the page place and the open pane grows by what is missing, and stays on its screen (the
        owner, 2.0.105); Qt makes it as wide as its new least width, here at once rather than one turn later."""
        layout = self.layout()
        if layout is None or not self.isVisible():
            return
        self._fit_the_screen()
        screen = self.screen().availableGeometry()
        if self.frameGeometry().height() > screen.height():  # grown past the screen's height: as high as the screen (Q227)
            self.resize(self.width(), screen.height() - self.frame_size().height())
        place = self.frameGeometry()
        if place.right() > screen.right():
            self.move(max(screen.left(), self.x() - (place.right() - screen.right())), self.y())
        place = self.frameGeometry()
        if place.bottom() > screen.bottom():  # grown downwards past the screen with a larger scale: moved up onto it (D-031)
            self.move(self.x(), max(screen.top(), self.y() - (place.bottom() - screen.bottom())))

    # One rule (the owner, 3.0.135): the pane on screen makes the window wider by the width it takes, the pane gone makes it
    # narrower by that width again, whatever made it appear or go: its button, the strip, the handle, or the page in view. Qt tells
    # the pane each time it appears or goes, also when the page it stands on is switched away, so the rule lives in one place.

    def _pane_on_screen(self) -> bool:
        """Whether the pane is part of what the window shows: open, on a profile page."""
        return self.pane.isVisibleTo(self) and self.area.currentIndex() == 0

    def _sized_by_the_pane(self) -> bool:
        """Whether the pane changes the window's width: for a window on screen of a size of its own, once it took its kept size."""
        return self._placed and self.isVisible() and not self.isMaximized() and not self.isFullScreen()

    def _taken_by_the_pane(self) -> int:
        """The width the window gives the pane on screen: the pane and its handle, less what the screen had no room for."""
        return max(0, self.splitter.handleWidth() + self.pane.width() - self._pane_short) if self._pane_on_screen() else 0

    def _laid_out_now(self) -> None:
        """The pane just appeared or went: the splitter's least width, and so the window's, counts now rather than one turn later;
        the places between the splitter and the window ask for that by a posted event, handled here at once."""
        self.splitter.refresh()
        QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest.value)
        layout = self.layout()
        if layout is not None:
            layout.activate()

    def _give_the_pane(self, width: int, without: int) -> None:
        """The window as wide as it is without the pane, plus the pane at this width and its handle, as far as the screen has room;
        what the screen has no room for comes from the page and is kept, so the pane's going gives back only what was grown. The
        window moves left onto its screen in _wide_enough."""
        self._laid_out_now()
        wanted = without + self.splitter.handleWidth() + width
        room = max(without, available_width(self) - self.frame_size().width())
        self.resize(min(wanted, room), self.height())
        self._pane_short = max(0, wanted - self.width())
        self._laid_out_now()
        total = max(1, sum(self.splitter.sizes()))
        width = min(width, total - self.profile_stack.minimumWidth())  # the page keeps its least width
        self.splitter.setSizes([max(1, total - width), width])

    def pane_appeared(self) -> None:
        """Wider by the pane at the width it opens at, or was left at."""
        if self._sized_by_the_pane():
            without = self._width_without if self._width_without is not None else self.width()
            self._give_the_pane(self._pane_coming or self.pane_width(), without)

    def pane_went(self) -> None:
        """Narrower by the width the pane took when it went; Qt keeps the window as wide as its page and sidebar need."""
        if not self._sized_by_the_pane():
            self._pane_short = 0
            return
        give_back = max(0, self.splitter.handleWidth() + self.pane.width() - self._pane_short)
        self._pane_short = 0
        # one turn later: a switch of page hides the pane before it shows the new page, so until then the window's least width is
        # still the one of the profile page, and would hold the window as wide as it was
        QTimer.singleShot(0, self, lambda: self._narrow_by(give_back))

    def _narrow_by(self, width: int) -> None:
        if width and self._sized_by_the_pane() and not self._pane_on_screen():  # unless the pane came back in that turn
            self._laid_out_now()
            self.resize(self.width() - width, self.height())

    def _fit_sidebar(self) -> None:
        """The owner's width, and wider when a page's name in the language in use needs more, so no name is cut (D-034)."""
        needed = self.sidebar.sizeHintForColumn(0) + 2 * self.sidebar.frameWidth() + scaled_size(SIDEBAR_AIR)
        self.sidebar.setFixedWidth(max(scaled_size(SIDEBAR_WIDTH), needed))
        self._fit_the_screen()  # the pages' least width follows the sidebar's, so the inside stays LEAST_INSIDE_WIDTH wide

    def _fit_the_screen(self) -> None:
        """The page place at least PAGE_WIDTH pixels wide; on a screen too narrow for the window that needs, it gives up exactly what is
        missing and scrolls sideways, so the window is never wider than the screen (the owner, Q209)."""
        rest = scaled_size(EDGE + BESIDE_SIDEBAR + STRIP_WIDTH) + self.sidebar.maximumWidth()  # margins, sidebar, strip or margin
        if self.pane.isVisibleTo(self) and self.area.currentIndex() == 0:
            rest += scaled_size(HANDLE_WIDTH + LEAST_WIDTH)
        room = available_width(self) - self.frame_size().width()
        least = max(0, min(scaled_size(PAGE_WIDTH), room - rest))
        for place in self.page_places:
            place.setMinimumWidth(least)
        grid = self.layout()
        if isinstance(grid, QGridLayout):  # the inside at least LEAST_INSIDE_WIDTH wide, as far as the screen has room (3.0.136)
            beside = scaled_size(EDGE + BESIDE_SIDEBAR) + self.sidebar.maximumWidth()
            grid.setColumnMinimumWidth(1, max(0, min(scaled_size(LEAST_INSIDE_WIDTH), room) - beside))
        self._laid_out_now()  # the window's least width follows at once, so it can be made as narrow as the screen below
        if self.width() > room:  # grown past the screen before the page place gave way
            self.resize(room, self.height())

    def close_pane(self) -> None:
        self.pane.hide()  # going, it narrows the window: pane_went
        self._fit_the_screen()
        self.strip.show_pane_open(False)  # in the window's margin, so the pages keep their width (D-029)
        self.info_button.setChecked(False)
        self.settings.sketch_open = False

    def pane_width(self) -> int:
        """The pane's width as it was left, kept at 100 %, at the scale in use; the first time its own width (D-031)."""
        return scaled_size(self.settings.sketch_width or OWN_WIDTH)

    def info_toggled(self, checked: bool) -> None:
        if checked:
            self.open_pane(self.pane_width())
        else:
            self.close_pane()

    def _keep_pane_width(self, width: int) -> None:
        self.settings.sketch_width = round(width / scale_factor())  # kept at 100 %, so another scale opens it as wide (D-031)

    def handle_moved(self, position: int, index: int) -> None:
        """Dragged past its least width, the pane folds to nothing but stays, with the handle under the mouse, so it opens
        again when the mouse goes back; it closes when the handle is let go there (the owner, 2.0.109)."""
        width = self.splitter.sizes()[1]
        if width > 0:
            self._keep_pane_width(width)

    def handle_let_go(self) -> None:
        if self.pane.isVisible() and self.splitter.sizes()[1] <= 0:
            self.close_pane()

    def strip_clicked(self) -> None:
        """A click on the strip's tab opens the closed pane and closes the open one, as the (i) does."""
        if self.pane.isVisible():
            self.close_pane()
        else:
            self.open_pane(self.pane_width())

    def sample_changed(self) -> None:
        self.settings.sketch_seconds = self.pane.seconds()
        self.settings.sketch_shape = self.pane.shape_name()
        self.draw()

    # --- preview ------------------------------------------------------------------------------------------------------------------

    def ask_preview(self) -> None:
        patterns = " ".join(f"*{suffix}" for suffix in sorted(KNOWN_EXTENSIONS))
        name = ask_open_file(self, _("Preview a video"), self.settings.last_folder, _('Videos ({patterns});;All files (*)').format(patterns=patterns), "preview_video")
        if name:
            self.preview(Path(name))

    def preview(self, video: Path) -> None:
        if self.profile is None or self._preview is not None:
            return
        later = not_yet_working(self.profile, self.settings.program)
        if later:
            tell(self, _("Not available yet"),
                                    _("These settings take effect in a later version:\n\n{settings}").format(settings="\n".join(later)))
            return
        profile = self.profile.copy(self.profile.name)

        def sheet(path: Video, cancelled: threading.Event, run: BackgroundRun) -> object:
            return make_sheet_image(path, profile, cancelled, lambda video, done, total: run.progress.emit(str(video), done, total))

        self._preview = BackgroundRun([video], sheet, 1)
        self._preview.progress.connect(self.preview_progress)
        self._preview.finished.connect(self.preview_ready)
        self._preview.all_done.connect(self.preview_done)
        self.say("")
        self.pane.show_progress(_("Reading the video…"))
        self.update_buttons()
        self._preview.start()

    def preview_progress(self, path: str, done: int, total: int) -> None:
        self.pane.show_progress(_('Frame {done} of {total}…').format(done=done, total=total))

    def preview_ready(self, path: str, value: object, error: str) -> None:
        if not self.isVisible():
            return
        if isinstance(value, Sheet):
            self.pane.show_progress("")
            self.last_preview = PreviewDialog(value, Path(path).name, self)
            self.last_preview.show()
        else:
            self.pane.show_progress(_('The preview could not be made: {error}').format(error=error))

    def preview_done(self) -> None:
        self._preview = None
        self.update_buttons()

    # --- the buttons --------------------------------------------------------------------------------------------------------------

    def restore_defaults(self) -> None:
        """The page in view back to its defaults, after a question: on a profile page that part of the profile shown (D-029)."""
        page = self.page()
        shared = page in SHARED_PAGES
        if not shared and self.profile is None:
            return
        restore = Choice(RESTORE, _("Restore Defaults"))
        cancel = Choice(CANCEL, _("Cancel"), QStyle.StandardPixmap.SP_DialogCancelButton)
        # the same question in every program and every section (APPLICATION-REQUIREMENTS 5.3 rule 3)
        if choose(self, QStyle.StandardPixmap.SP_MessageBoxQuestion, _("Restore defaults"), _("Restore the default values on this page?"),
                  (), (restore, cancel), CANCEL, CANCEL) != RESTORE:
            return
        if page == KEYBOARD:
            self.shortcut_page.show_keys(default_shortcuts())
        for spec in FIELDS:
            if spec.tab != page:
                continue
            if shared:
                if spec.key == THEME_KEY:
                    self.theme_chosen = True
                self.settings.program.set(spec.key, default_of(spec))
                show_at_once(spec.key, default_of(spec))
            elif self.profile is not None:
                self.profile.set(spec.key, spec.default)
                self.changed.add(self.profile.name)
            editor = self.editors.get(spec.key)
            if editor is not None:
                editor.show(default_of(spec))
        self.refresh()

    def apply(self) -> bool:
        """Every change of every page and every profile is written; True when all of it was."""
        failed: list[str] = []
        for name in sorted(self.changed):
            visited = self.visited.get(name)
            if visited is None:
                continue
            profile = visited.profile
            try:
                save_profile(profile)
            except (OSError, ValueError) as error:
                failed.append(_('The profile {name} could not be saved ({reason}).').format(name=name, reason=reason_of(error)))
                continue
            self.changed.discard(name)
            visited.kept = dict(profile.values)
            visited.problems = ""
        try:
            save_settings(self.settings)
        except OSError as error:
            failed.append(_('The settings could not be saved ({reason}); they apply until the program closes.').format(reason=reason_of(error)))
        else:
            self.settings.problems.clear()  # the whole file was written with usable values: the load problems are over
            self.kept_program = dict(self.settings.program.values)
            self.kept_shortcuts = _copied(self.settings.shortcuts)
            self.follow_shortcuts()
            if self.theme_chosen:
                forget_theme_of_this_run()  # the theme saved now is the theme of this run too
        self.say("\n".join(failed))
        self.update_buttons()
        if failed:
            tell(self, _(TITLE), "\n".join(failed))
        return not failed

    def ok(self) -> None:
        if self.apply():
            self.keep_place()
            self.accept()

    @override
    def reject(self) -> None:
        """Cancel, Esc and the window's cross: with unsaved changes it first asks whether to save them (APPLICATION-REQUIREMENTS 5.3
        rule 7). Discard keeps nothing changed since the last Apply and puts the language, theme and scaling back at once (D-029);
        Save does what OK does; Cancel leaves the window open as it is."""
        if self.pending():
            answer = choose(self, QStyle.StandardPixmap.SP_MessageBoxQuestion, _("Unsaved changes"), _("Save the changes you made in Settings?"),
                            (Choice(DISCARD, _("Discard")),),
                            (Choice(SAVE, _("Save"), QStyle.StandardPixmap.SP_DialogOkButton),
                             Choice(CANCEL, _("Cancel"), QStyle.StandardPixmap.SP_DialogCancelButton)), "", CANCEL)  # no default button
            if answer == SAVE:
                self.ok()
                return
            if answer != DISCARD:
                return
        self.discard()

    def discard(self) -> None:
        """Every change since the last Apply undone, and the window closed."""
        if self.settings.program.values != self.kept_program:
            self._closing = True
            shown = dict(self.settings.program.values)
            self.settings.program.values = dict(self.kept_program)
            for key in AT_ONCE:
                if shown.get(key) != self.kept_program.get(key):
                    show_at_once(key, self.kept_program.get(key, default_of(BY_KEY[key])))
        if self.settings.shortcuts != self.kept_shortcuts:
            self.shortcut_page.show_keys(self.kept_shortcuts)
        if self.theme_chosen and (this_run := theme_of_this_run()) is not None:
            apply_colours(this_run)  # Cancel gives back the theme the window opened in, the one --dark or --light started with (D-037)
        self.changed.clear()
        self.keep_place()
        super().reject()

    # --- place and closing --------------------------------------------------------------------------------------------------------

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        """Qt may make the window wider or higher than its screen after the page place gave way to a narrow screen, or after a larger
        UI scaling: then it fits the screen again and stands on it, one turn later, when Qt is done (D-031, Q227)."""
        super().resizeEvent(event)
        if not self._pane_on_screen():
            self._width_without = self.width()
        if not self.windowState() & (Qt.WindowState.WindowMaximized | Qt.WindowState.WindowFullScreen):
            self._normal_given = self._taken_by_the_pane()
        screen = self.screen().availableGeometry()
        place = self.frameGeometry()
        if self.isVisible() and not self.isMaximized() and (place.width() > screen.width() or place.height() > screen.height()):
            QTimer.singleShot(0, self, self._wide_enough)  # a resize inside resizeEvent is overridden by Qt's own geometry handling

    @override
    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self._placed:
            return
        self._placed = True
        handle = self.windowHandle()
        if handle is not None:  # moved to another screen: its least height and width fit that screen (Q227, a reviewer of 2.0.119)
            handle.screenChanged.connect(self._screen_changed)
        kept = self.settings.window_places.get(PLACE, "") or self.settings.window_places.get(OLD_PLACE, "")
        if kept:
            self._laid_out_now()  # its least width as the shown window has it, so the kept size is not held wider than it was
            self.restoreGeometry(QByteArray.fromBase64(kept.encode()))
        if kept and not (self.isMaximized() or self.isFullScreen()):  # maximized, it keeps the size of its screen
            # kept without the pane; the pane on screen adds its width (the owner, 3.0.135)
            without = self.width() - self._kept_pane_width()
            wanted = without + (self.splitter.handleWidth() + self.pane_width() if self._pane_on_screen() else 0)
            room = max(without, available_width(self) - self.frame_size().width())
            self.resize(min(wanted, room), self.height())
            self._pane_short = max(0, wanted - self.width())  # on a smaller screen than it was kept on: only what fits is given
        QTimer.singleShot(0, self, lambda: self._sizes(not kept))  # one turn later, when the frame around it is known
        if self.settings.sketch_open:  # again once shown: before, the splitter had no width to divide
            QTimer.singleShot(0, self, lambda: self.open_pane(self.pane_width()))

    def _screen_changed(self, _screen: QScreen) -> None:
        QTimer.singleShot(0, self, self._on_another_screen)  # one turn later, when the window has its place on the new screen

    def _on_another_screen(self) -> None:
        if self.isVisible():
            self._sizes(False)
            self._wide_enough()

    def frame_size(self) -> QSize:
        """The title bar and the frame the system puts around the window; when it does not know them yet, the title bar the
        style would draw."""
        frame = self.frameGeometry().size() - self.geometry().size()
        # known once it has a height: a frame without side borders, as on KDE, is 0 wide (3.0.136)
        if frame.height() <= 0 and QGuiApplication.platformName() != "offscreen":
            frame = QSize(0, self.style().pixelMetric(QStyle.PixelMetric.PM_TitleBarHeight))
        return frame.expandedTo(QSize(0, 0))

    def least_inside_height(self) -> int:
        """The least height of the inside: the margin above, the General page with every group at its own height, the room above the
        buttons, the buttons and the margin below; so on General the sidebar ends on the bottom line of the Factory reset frame (the
        owner, 3.1.155). Worked out from the gaps of the application requirements 4.3, at the UI scaling in use."""
        margins = self.grid.contentsMargins()
        page = self.pages[GENERAL].sizeHint().height()
        return margins.top() + page + self.grid.verticalSpacing() + self.bottom_row.sizeHint().height() + margins.bottom()

    def _sizes(self, first: bool) -> None:
        """The least size of the inside, LEAST_INSIDE_WIDTH by least_inside_height(), wider where the page place of PAGE_WIDTH pixels,
        the sidebar and the open pane need it (2.0.105, the owner, 3.0.136). The first time it opens at that least size. A page that
        does not fit scrolls in its own place."""
        frame = self.frame_size()
        self._fit_the_screen()
        # The window's inside scales, its frame is the system's (D-031); on a screen not as high as the inside and the frame, the least
        # height gives way to the screen, so the buttons stay on it and a page that does not fit scrolls in its own place (Q227).
        least = min(self.least_inside_height(), available_height(self) - frame.height())  # its title bar stays on the screen
        self.setMinimumHeight(least)
        if first:
            self.resize(1, least)  # Qt keeps it at its least width

    def _kept_pane_width(self) -> int:
        """The width the kept size gave the pane. Kept by 3.0.134 or before, the size held the open pane whatever page showed: it is
        read once by that rule (the owner, 3.0.135)."""
        given = self.settings.window_places.get(PANE_PLACE, "")
        if given.isdigit():
            return int(given)
        return self.splitter.handleWidth() + self.pane_width() if self.settings.sketch_open else 0

    def keep_place(self) -> None:
        """Where the window stood and the state of the drawing pane are kept (D-017); a settings file that held values this
        program could not use is never written over for that alone."""
        self.settings.window_places[PLACE] = bytes(self.saveGeometry().toBase64().data()).decode()
        if not self.settings.sketch_width and self._pane_on_screen() and self.pane.width() > 0:
            # the first opening gave the pane its least width, not its own: it opens again as it was left (the owner, Q256)
            self._keep_pane_width(self.pane.width())
        maximized = self.isMaximized() or self.isFullScreen()  # its kept size is its normal size, which the pane did not change
        self.settings.window_places[PANE_PLACE] = str(self._normal_given if maximized else self._taken_by_the_pane())
        self.settings.window_places.pop(OLD_PLACE, None)  # read once, when the window first opened after 2.0.125 (D-034)
        if self.settings.problems:
            return
        try:
            save_settings(self.settings)
        except OSError:
            pass  # where a window stood is a convenience: it is never worth a message

    # --- the keys of this window (D-039) ------------------------------------------------------------------------------------------

    def follow_shortcuts(self) -> None:
        """This window's keys as last kept by Apply: the drawing, the previous and the next section."""
        actions: dict[str, Callable[[], None]] = {"drawing": self.toggle_pane, "previous_section": lambda: self.step_section(-1),
                                                  "next_section": lambda: self.step_section(1)}
        for shortcut in self.own_shortcuts:
            shortcut.setEnabled(False)
            shortcut.deleteLater()
        self.own_shortcuts = []
        for action, run in actions.items():
            for key in self.kept_shortcuts.get(action, []):
                shortcut = QShortcut(QKeySequence(key, QKeySequence.SequenceFormat.PortableText), self)
                shortcut.activated.connect(run)
                self.own_shortcuts.append(shortcut)

    def keeps_its_key(self, watched: QObject, event: QEvent) -> bool:
        """A key of the previous or the next section pressed in a number box or a dropdown of this window goes to that box, which
        uses it itself; pressed anywhere else, the slider and the text fields included, it goes to this window (the owner, 3.1.158)."""
        if not isinstance(event, QKeyEvent) or not isinstance(watched, QWidget) or watched.window() is not self:
            return False
        pressed = QKeySequence(QKeyCombination(event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier, Qt.Key(event.key())))
        sections = {QKeySequence(key, QKeySequence.SequenceFormat.PortableText) for action in ("previous_section", "next_section")
                    for key in self.kept_shortcuts.get(action, [])}
        if pressed not in sections:
            return False
        box: QWidget | None = watched
        while box is not None and box is not self:
            if isinstance(box, (QAbstractSpinBox, QComboBox)):
                event.accept()  # the box takes the key
                return True
            box = box.parentWidget()
        event.ignore()  # the shortcut takes it, also from a widget that would have kept it for itself
        return True

    def toggle_pane(self) -> None:
        """The drawing open or closed, as the (i) and the strip do; only where it stands, on a profile page with a profile."""
        if self.area.currentIndex() == 0 and self.profile is not None:
            self.strip_clicked()

    def step_section(self, step: int) -> None:
        """The section before or after the one in view, in the sidebar's order; nothing past the first or the last."""
        at = TABS.index(self.page()) + step
        if 0 <= at < len(TABS):
            self.sidebar.setCurrentItem(self.items[TABS[at]])

    @override
    def done(self, result: int) -> None:
        """OK, Cancel, Esc and the window's cross all end here: a preview still being made is stopped and its window closed."""
        application = QApplication.instance()
        if application is not None:
            application.removeEventFilter(self.key_keeper)
        if self.last_preview is not None:
            self.last_preview.close()
        if self._preview is not None:
            self._preview.cancel()
            self._preview.wait(10)
        super().done(result)


class OneLine(QLabel):
    """A message on one line: what does not fit the width ends in "…", so it shows that it goes on; its hover holds it in full
    (the owner, 3.0.136)."""

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        place = self.contentsRect()
        shown = self.fontMetrics().elidedText(" ".join(self.text().split()), Qt.TextElideMode.ElideRight, place.width())
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.drawText(place, int(self.alignment()), shown)
        painter.end()


class ChosenStack(QStackedWidget):
    """Groups in one place, of which one shows: the place is as high and as wide as the one that shows, so a page does not scroll
    through the room of a larger one that is hidden (2.0.102, 2.0.103)."""

    def __init__(self) -> None:
        super().__init__()
        self.currentChanged.connect(self.chosen)

    def chosen(self, index: int) -> None:
        self.updateGeometry()  # the page around it lays itself out again for the height of the group that shows now

    @override
    def sizeHint(self) -> QSize:
        shown = self.currentWidget()
        return shown.sizeHint() if shown is not None else QSize(0, 0)

    @override
    def minimumSizeHint(self) -> QSize:
        shown = self.currentWidget()
        return shown.minimumSizeHint() if shown is not None else QSize(0, 0)


def available_width(window: QWidget) -> int:
    """The width of the screen the window stands on, without the task bar."""
    return window.screen().availableGeometry().width()


def available_height(window: QWidget) -> int:
    """The height of the screen the window stands on, without the task bar."""
    return window.screen().availableGeometry().height()


class _KeyKeeper(QObject):
    """Looks at every event of the program for the one question its window asks: who gets a key of the sections."""

    def __init__(self, window: "SettingsWindow") -> None:
        super().__init__(window)
        self.window = window

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        return event.type() == QEvent.Type.ShortcutOverride and self.window.keeps_its_key(watched, event)


def _copied(shortcuts: dict[str, list[str]]) -> dict[str, list[str]]:
    return {action: list(keys) for action, keys in shortcuts.items()}


def _scrolling(page: QWidget) -> QScrollArea:
    """A page in a place of its own that scrolls when the window is smaller than the page, so the sidebar, the profile row and
    the buttons stay where they are (2.0.101)."""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setBackgroundRole(QPalette.ColorRole.Window)
    scroll.viewport().setAutoFillBackground(False)
    page.setAutoFillBackground(False)
    scroll.setWidget(page)
    return scroll

