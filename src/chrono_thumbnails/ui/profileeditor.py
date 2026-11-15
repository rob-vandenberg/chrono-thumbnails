"""The profile editor (decisions D-008, D-015): the list of profiles with New, Copy, Rename, Delete, Import and Export (D-027), and the Options window of the
reference program with its groups; buttons open the smaller windows. Everything is built from fields.py. A field that takes effect in
a later version says so in its label and its hover text. Preview makes the sheet of one video
with the settings on screen, saved or not."""
import threading
from pathlib import Path
from typing import override

from PySide6.QtCore import QByteArray, QEvent, QMargins, QSize, Qt
from PySide6.QtGui import QCloseEvent, QPixmap, QShowEvent
from PySide6.QtWidgets import (QApplication, QDialog, QGridLayout, QGroupBox, QHBoxLayout, QInputDialog, QLabel, QListWidget, QMessageBox,
                               QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

from chrono_thumbnails.config.fields import (AUTOMATIC, BY_KEY, EFFECTS, ENVIRONMENT, FIELDS, HEADER_FONT, HEADER_TEXT, MATRIX_GROUPS,
                                             SETTINGS, SHEET, SIMPLE, SPECIAL, TABS, FieldValue)
from chrono_thumbnails.config.profile import (SUFFIX, Profile, ProfileFileError, delete_profile, export_profile, file_of, import_profile,
                                               list_profiles, load_profile, rename_profile, save_profile, valid_name)
from chrono_thumbnails.config.settings import Settings
from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.core.videonames import KNOWN_EXTENSIONS
from chrono_thumbnails.ui.ownwindows import ask_open_file, ask_save_file, ask_text
from chrono_thumbnails.ui.optionwindows import show_what_applies, LATER_HOVER, FieldEditor, OptionWindow, group_box, groups_of
from chrono_thumbnails.ui.runner import BackgroundRun
from chrono_thumbnails.ui.sheetjob import Sheet, make_sheet_image, not_yet_working

# --- Version ------------------------------------------------------------
__version__ = "profileeditor.py 1.1.84"

# --- Version history ----------------------------------------------------
# v1.1.84: OK and Cancel sit on the bottom of their row, so only the window's margin is below them (D-015)
# v1.1.83: The window is never smaller than where the groups still fit, unless the screen is smaller (D-015)
# v1.1.82: A taller window gives its extra height to the header text box, not to empty space (D-020)
# v1.1.81: Preview stands with the window buttons and the status line beside OK and Cancel, as the owner drew it (D-015)
# v1.1.80: The window's layout number is 4, because the header text box is now three lines high and the window shorter (D-020)
# v1.0.76: The Advanced Timeline Control in two columns, with one sentence per line (D-018 item 16)
# v1.0.75: OK and Cancel in the place of Save and Close, Background in a window of its own, and Cancel writes nothing (D-015)
# v0.0.68: The Matrix Type is a dropdown with the chosen type\'s section under it; the gaps, the margin and the largest sheet
#          size are in a group of their own; the Layout, Special Matrix and Aspect Ratio windows are gone (D-015)
# v0.0.63: Export's dialog adds .json itself, so it asks before it replaces the file really written (D-027)
# v0.0.61: Import and Export of profiles; the preview's work takes a video by web address too (D-027)
# v0.0.32: The button bar sits outside the scroll area at the right edge, so it is never scrolled out of view (D-015)
# v0.0.31: Spare width goes to the groups, so the button bar stays at the right edge at its own width (D-015)
# v0.0.30: One column of groups; Layout and Effects open by buttons; three buttons get the owner's short names (D-015)
# v0.0.29: The Options groups in 2 rows of 2 columns by topic, each group at its own size; the window opens at its natural size
#          (its size is kept under a new name, so the old near-full-screen size is not used again) (D-015)
# v0.0.21: The header's two sections take the place of Technical details, one under the other (D-020)
# v0.0.5: The Environment window left the profile editor: Profiles, Environment and Settings are separate (D-017)
# v0.0.4: The project is called Chrono Thumbnails
# v0.0.3: The Options window of the reference program with its groups and smaller windows; the field widgets moved to optionwindows.py
# v0.0.2: Discard really goes back to the saved profile; the main window's profile is followed through renames and deletes; no preview after closing
# v0.0.1: Initial

__all__ = ["LATER_HOVER", "ProfileEditor"]

OPTIONS = "Options"
WINDOW_LAYOUT = 5  # raised whenever the arrangement changes: 5 is Preview in the button column and the status line in the bottom row (1.1.81)
MESSAGE_LINES = 2  # the status line beside OK and Cancel is always this high, so a message changes nothing on screen (D-015)
PREVIEW_GAP = 16  # between the buttons that open a window and Preview, which does something itself (D-015)
LAYOUT_ROUNDS = 10  # more than the depth of nested layouts in the Options window
BACKGROUND = "Background"
OPTIONS_CELLS: list[list[list[str]]] = [  # the Options window: one column of groups from top to bottom; the rest open by buttons (D-015)
    [["Matrix Type", AUTOMATIC, SIMPLE, SPECIAL, SHEET, HEADER_TEXT, HEADER_FONT]],
]
WINDOW_COLUMNS: dict[str, list[list[str]]] = {  # the groups of each smaller window, column by column
    EFFECTS: [["Tile Effects", "Other Effects"]],
    "Advanced Timeline Control": [["Timeline Flow", "Specific timestep", "Randomize", "Cut first", "Cut last"],
                                  ["Density: Intro", "Density: Outro", "Frames"]],
    "Miscellaneous": [["Miscellaneous"]],
}
WINDOW_BUTTONS: dict[str, str] = {EFFECTS: "Effects", "Advanced Timeline Control": "Timeline Control",  # the owner's short names
                                  "Miscellaneous": "Miscellaneous", BACKGROUND: "Background"}


class PreviewDialog(QDialog):
    def __init__(self, sheet: Sheet, title: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Preview: {title}")
        grid = sheet.layout.grid
        label = QLabel()
        label.setPixmap(QPixmap.fromImage(sheet.image))
        scroll = QScrollArea()
        scroll.setWidget(label)
        details = QLabel(f"Grid {grid.columns} x {grid.rows}, thumbnails {grid.thumbnail_width} x {grid.thumbnail_height}, "
                         f"sheet {sheet.image.width()} x {sheet.image.height()} pixels")
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        layout.addWidget(details)
        layout.addWidget(scroll)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self.resize(min(1600, sheet.image.width() + 40), min(1000, sheet.image.height() + 100))


class ProfileEditor(QDialog):
    def __init__(self, chosen: str, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Profiles")
        self.settings = settings
        self.profile: Profile | None = None
        self.dirty = False
        self._preview: BackgroundRun | None = None
        self.last_preview: PreviewDialog | None = None
        self.followed: str | None = chosen  # the main window's chosen profile under its current name; None once it is deleted

        self.names = QListWidget()
        self.new_button = QPushButton("New")
        self.copy_button = QPushButton("Copy")
        self.rename_button = QPushButton("Rename")
        self.delete_button = QPushButton("Delete")
        self.import_button = QPushButton("Import…")
        self.import_button.setToolTip("Add a profile from a profile file (.json)")
        self.export_button = QPushButton("Export…")
        self.export_button.setToolTip("Write this profile, as shown, to a profile file (.json)")
        left = QVBoxLayout()
        left.addWidget(self.names)
        buttons = QGridLayout()  # two by two, so the profile list stays narrow
        for place, button in enumerate((self.new_button, self.copy_button, self.rename_button, self.delete_button, self.import_button,
                                         self.export_button)):
            buttons.addWidget(button, place // 2, place % 2)
        left.addLayout(buttons)

        self.editors: dict[str, FieldEditor] = {}
        self.options = QWidget()
        grid = QGridLayout(self.options)
        # Background has a window of its own, so its group is not built here (D-015)
        boxes = {title: group_box(title, specs, self.editors, self.field_changed, self.current)
                 for title, specs in groups_of(FIELDS, OPTIONS).items() if title != BACKGROUND}
        # the Matrix Type's own section is the only matrix group in sight; the others keep their values but are not shown (D-015)
        self.matrix_boxes: dict[str, QGroupBox] = {mode: boxes[group] for mode, group in MATRIX_GROUPS.items() if group in boxes}
        for row, cells in enumerate(OPTIONS_CELLS):
            for column, titles in enumerate(cells):
                grid.addLayout(self._cell([boxes.pop(title) for title in titles if title in boxes]), row, column)
        if boxes:  # a group without a place still shows, in a row of its own
            grid.addLayout(self._cell(list(boxes.values())), len(OPTIONS_CELLS), 0, 1, max(len(cells) for cells in OPTIONS_CELLS))
        header_row = next((row for row, cells in enumerate(OPTIONS_CELLS) for titles in cells if HEADER_TEXT in titles), None)
        if header_row is None:
            grid.setRowStretch(grid.rowCount(), 1)  # no header text here: spare height stays below the groups
        else:
            grid.setRowStretch(header_row, 1)  # a taller window gives its extra height to the header text box (D-020)
        option_columns = max(len(cells) for cells in OPTIONS_CELLS)
        for column in range(option_columns):
            grid.setColumnStretch(column, 1)  # spare width goes to the groups
        side = QVBoxLayout()
        self.windows: dict[str, OptionWindow] = {}
        self.window_buttons: dict[str, QPushButton] = {}
        self.window_keys: dict[str, list[str]] = {}  # the fields each window holds, for putting them back on Cancel
        self._kept: dict[str, dict[str, FieldValue]] = {}  # their values as a window opened
        self._was_dirty: dict[str, bool] = {}  # and whether the profile had unsaved changes then
        own_windows = [tab for tab in TABS[1:] if tab not in (SETTINGS, ENVIRONMENT)]  # those windows belong to the program (D-017)
        for window in [*own_windows, BACKGROUND]:  # Background has a window and a button of its own (D-015)
            if window == BACKGROUND:
                groups = {BACKGROUND: [spec for spec in FIELDS if spec.tab == OPTIONS and spec.group == BACKGROUND]}
                columns = [[BACKGROUND]]
            else:
                groups = groups_of(FIELDS, window)
                placed = [title for column in WINDOW_COLUMNS.get(window, []) for title in column]
                columns = [[name for name in column if name in groups] for column in WINDOW_COLUMNS.get(window, [])]
                columns = [*columns, [title for title in groups if title not in placed]]  # a group without a place still shows
            self.window_keys[window] = [spec.key for column in columns for title in column for spec in groups.get(title, [])]
            boxes = [[group_box(title, groups[title], self.editors, self.field_changed, self.current) for title in column] for column in columns if column]
            self.windows[window] = OptionWindow(window, boxes, self, settings, lambda window=window: self.put_back(window))
            self.windows[window].accepted.connect(lambda window=window: self.forget_kept(window))  # its OK: nothing to put back
            button = QPushButton(WINDOW_BUTTONS.get(window, window))
            button.clicked.connect(lambda checked=False, window=window: self.open_window(window))
            self.window_buttons[window] = button
            side.addWidget(button)
        self.preview_button = QPushButton("Preview…")
        self.preview_button.setToolTip("Make the sheet of one video with these settings, without saving it")
        side.addSpacing(PREVIEW_GAP)  # it does something instead of opening a window, so it stands apart (D-015)
        side.addWidget(self.preview_button)
        side.addStretch()
        self.button_bar = QWidget()  # outside the scroll area, so it is never scrolled out of view (D-015)
        self.button_bar.setLayout(side)
        side.setContentsMargins(0, 0, 0, 0)
        self.button_bar.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)  # as wide as its widest button, once styled
        self.options_scroll = QScrollArea()
        self.options_scroll.setWidgetResizable(True)
        self.options_scroll.setWidget(self.options)

        self.problems = QLabel()
        self.problems.setWordWrap(True)
        self.problems.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.problems.setFixedHeight(MESSAGE_LINES * self.problems.fontMetrics().lineSpacing())  # always its room, so nothing moves
        self.problems.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)  # the room left over, however little
        self.save_button = QPushButton("OK")  # keeps the profile and closes (D-015)
        self.close_button = QPushButton("Cancel")  # closes and writes nothing of what was edited here
        bottom = QHBoxLayout()
        bottom.addWidget(self.problems, 1, Qt.AlignmentFlag.AlignTop)  # beside the buttons, two lines of its own (D-015)
        bottom.addWidget(self.save_button, 0, Qt.AlignmentFlag.AlignBottom)  # on the bottom, so only the margin is below them
        bottom.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignBottom)
        right = QVBoxLayout()
        middle = QHBoxLayout()
        middle.addWidget(self.options_scroll, 1)  # the groups take the spare width; only they scroll
        middle.addWidget(self.button_bar)
        right.addLayout(middle)
        right.addLayout(bottom)
        layout = QHBoxLayout(self)
        self.names.setMaximumWidth(200)  # profile names are short: the room goes to the options
        layout.addLayout(left)
        layout.addLayout(right, 1)

        self.new_button.clicked.connect(self.new_profile)
        self.copy_button.clicked.connect(self.copy_profile)
        self.rename_button.clicked.connect(self.rename_current)
        self.delete_button.clicked.connect(self.delete_current)
        self.import_button.clicked.connect(self.import_file)
        self.export_button.clicked.connect(self.export_file)
        self.preview_button.clicked.connect(self.ask_preview)
        self.save_button.clicked.connect(self.keep_and_close)
        self.close_button.clicked.connect(self.leave_without_saving)
        self.names.currentTextChanged.connect(self.switch_to)

        self.fill_names(chosen)  # first: the profile's values, such as a font's name, set the width of their lines
        saved = settings.profile_window_geometry if settings.profile_window_layout == WINDOW_LAYOUT else ""  # a size of another layout is not used
        self._natural_on_show = not saved  # sized when first shown: styles widen buttons only then
        self._settled = False  # the first showing measures the window, whether or not it opens at a size of its own
        if saved:
            self.restoreGeometry(QByteArray.fromBase64(saved.encode()))

    def say(self, message: str) -> None:
        """Put a message in the line beside OK and Cancel, with the whole of it on hover: that line holds two lines of text,
        and a profile that was repaired in several ways has more to say than that (D-015)."""
        self.problems.setText(message)
        self.problems.setToolTip(message)

    def current(self, key: str) -> FieldValue:
        return self.profile.values[key] if self.profile is not None else BY_KEY[key].default

    def room_on_screen(self) -> QSize:
        """The free part of the screen minus the window's frame: a larger window would hide Save and Close; the groups scroll then."""
        frame = self.frameGeometry().size() - self.geometry().size()
        return self.screen().availableGeometry().size() - frame

    def natural_size(self) -> QSize:
        """The size at which every group shows at its own size without scrolling (D-015)."""
        layout = self.layout()
        margins = layout.contentsMargins() if layout is not None else QMargins()
        spacing = max(0, layout.spacing()) if layout is not None else 0
        frame = 2 * self.options_scroll.frameWidth()
        content = self.options.sizeHint()
        below = max(self.problems.height(), self.save_button.sizeHint().height()) + spacing  # the message beside the buttons
        left_item = layout.itemAt(0) if layout is not None else None  # the profile list with its buttons, as wide as they need
        left = left_item.sizeHint().width() if left_item is not None else self.names.maximumWidth()
        width = margins.left() + left + spacing + content.width() + frame + spacing + self.button_bar.sizeHint().width() + margins.right()
        height = margins.top() + content.height() + frame + below + margins.bottom()
        return QSize(width, height)

    @staticmethod
    def _cell(boxes: list[QGroupBox]) -> QVBoxLayout:
        """One place of the Options window: its groups from top to bottom, each as high as its own lines. The header text group
        is the one that grows: room left over in a taller window goes to the box the person types the header in (D-020)."""
        cell = QVBoxLayout()
        growing = False
        for box in boxes:
            if box.title() == HEADER_TEXT:
                cell.addWidget(box, 1)
                growing = True
            else:
                cell.addWidget(box)
        if not growing:
            cell.addStretch()  # the groups stay together at the top
        return cell

    def open_window(self, window: str) -> None:
        shown = self.windows[window]
        if not shown.isVisible():  # pressing the button again never throws away what the window opened with (D-015)
            self._kept[window] = {key: self.current(key) for key in self.window_keys.get(window, [])}
            self._was_dirty[window] = self.dirty  # Cancel there leaves the profile as unchanged as it was before
        shown.show()
        shown.raise_()
        shown.activateWindow()

    def close_smaller_windows(self) -> None:
        """The smaller windows close and forget what they opened with: their values belong to the profile that was being edited
        then, and that profile is no longer the one in hand (D-015)."""
        self._kept.clear()
        self._was_dirty.clear()
        for shown in self.windows.values():
            if shown.isVisible():
                shown.keep_place()  # where it stood is kept, as a Cancel of its own would keep it
                shown.hide()

    def forget_kept(self, window: str) -> None:
        """That window was answered, so what it opened with is no longer the answer to a later Cancel (D-015)."""
        self._kept.pop(window, None)
        self._was_dirty.pop(window, None)

    def put_back(self, window: str) -> None:
        """Cancel in one of the smaller windows: its fields back to the values they had when that window opened. Nothing was
        written to disk in the meantime, so the profile itself is only written when the editor's own OK is pressed (D-015)."""
        for key, value in self._kept.get(window, {}).items():
            if self.profile is not None:
                self.profile.set(key, value)
            editor = self.editors.get(key)
            if editor is not None:
                editor.show(value)
        if self._kept.get(window):
            show_what_applies(self.editors, self.current)  # the box that applies again is the one on screen (D-018 item 16)
            self.dirty = self._was_dirty.get(window, self.dirty)  # nothing of that window is changed any more
            self.show_matrix_section()
            self.update_buttons()
        self.forget_kept(window)  # it was answered: a later close may not put these values back a second time

    # --- the list -----------------------------------------------------------------------------------------------------------------

    def current_name(self) -> str:
        return self.profile.name if self.profile is not None else ""

    def fill_names(self, chosen: str) -> None:
        names = list_profiles()
        self.names.blockSignals(True)
        self.names.clear()
        self.names.addItems(names)
        self.names.blockSignals(False)
        matches = self.names.findItems(chosen, Qt.MatchFlag.MatchExactly)
        target = matches[0] if matches else self.names.item(0)
        if target is not None:
            self.names.setCurrentItem(target)
            if self.profile is None or self.profile.name != target.text():
                self.show_profile(target.text())
        else:
            self.profile = None
        self.update_buttons()

    def show_profile(self, name: str) -> None:
        self.close_smaller_windows()  # another profile: a smaller window's Cancel must never put this profile's values in it
        loaded = load_profile(name)
        self.profile = loaded.profile
        for key, editor in self.editors.items():
            editor.show(self.profile.values[key])
        self.say("\n".join(loaded.problems))
        show_what_applies(self.editors, self.current)
        self.show_matrix_section()
        self.dirty = False
        self.update_buttons()

    def switch_to(self, name: str) -> None:
        if not name or (self.profile is not None and name == self.profile.name):
            return
        if not self.settle_changes():
            previous = self.names.findItems(self.current_name(), Qt.MatchFlag.MatchExactly)
            self.names.blockSignals(True)
            if previous:
                self.names.setCurrentItem(previous[0])
            self.names.blockSignals(False)
            return
        self.show_profile(name)

    def settle_changes(self) -> bool:
        """True when it is fine to leave the current profile: nothing changed, or the person saved or discarded the changes."""
        if not self.dirty or self.profile is None:
            return True
        answer = QMessageBox.question(self, "Unsaved changes", f"Save the changes to the profile {self.profile.name}?",
                                      QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Save:
            return self.save()
        if answer == QMessageBox.StandardButton.Discard:
            self.show_profile(self.profile.name)  # back to the saved profile, so no later step keeps the discarded edits
            return True
        return False

    def ask_name(self, title: str, start: str, label: str = "Profile name:") -> str | None:
        while True:
            name, accepted = ask_text(self, title, label, start)
            if not accepted:
                return None
            if not valid_name(name):
                QMessageBox.information(self, title, "A profile name cannot be empty, start or end with a space, start with a dot, or hold a slash.")
            elif file_of(name).exists():
                QMessageBox.information(self, title, f"A profile named {name} already exists.")
            else:
                return name
            start = name

    def _create(self, profile: Profile) -> bool:
        try:
            save_profile(profile)
        except OSError as error:
            QMessageBox.information(self, "Profiles", f"The profile could not be saved ({error.strerror or type(error).__name__}).")
            return False
        self.dirty = False
        self.profile = None
        self.fill_names(profile.name)
        return True

    def import_file(self) -> None:
        """Import: a profile file the person chooses, checked as a loaded profile (D-012); a name that exists is asked again (D-027)."""
        if not self.settle_changes():
            return
        chosen = ask_open_file(self, "Import a profile", self.settings.last_folder, f"Profiles (*{SUFFIX});;All files (*)")
        if not chosen:
            return
        try:
            loaded = import_profile(Path(chosen).read_text(encoding="utf-8"), Path(chosen).name)
        except ProfileFileError as error:
            QMessageBox.information(self, "Import profile", f"{chosen} could not be imported: {error}.")
            return
        except (OSError, UnicodeDecodeError) as error:
            reason = error.strerror if isinstance(error, OSError) and error.strerror else type(error).__name__
            QMessageBox.information(self, "Import profile", f"{chosen} could not be read ({reason}).")
            return
        profile = loaded.profile
        if file_of(profile.name).exists():
            name = self.ask_name("Import profile", profile.name, f"A profile named {profile.name} already exists. Name of the imported profile:")
            if name is None:
                return
            profile = profile.copy(name)
        if self._create(profile):
            self.say("\n".join(problem.replace(loaded.profile.name, profile.name, 1) for problem in loaded.problems))

    def export_file(self) -> None:
        """Export: the profile as shown, saved or not, to a profile file the person chooses (D-027)."""
        if self.profile is None:
            return
        start = str(Path(self.settings.last_folder) / (self.profile.name + SUFFIX)) if self.settings.last_folder else self.profile.name + SUFFIX
        # "backup" is backup.json before the window asks about writing over it
        chosen = ask_save_file(self, "Export the profile", start, f"Profiles (*{SUFFIX})", SUFFIX.removeprefix("."))
        if not chosen:
            return
        path = Path(chosen) if Path(chosen).suffix else Path(chosen + SUFFIX)
        try:
            export_profile(self.profile, path)
        except OSError as error:
            QMessageBox.information(self, "Export profile", f"The profile could not be written to {path} ({error.strerror or type(error).__name__}).")

    def new_profile(self) -> None:
        if not self.settle_changes():
            return
        name = self.ask_name("New profile", "")
        if name is not None:
            self._create(Profile(name))

    def copy_profile(self) -> None:
        if self.profile is None or not self.settle_changes():
            return
        name = self.ask_name("Copy profile", f"{self.profile.name} copy")
        if name is not None:
            self._create(self.profile.copy(name))

    def rename_current(self) -> None:
        if self.profile is None or not self.settle_changes():
            return
        name = self.ask_name("Rename profile", self.profile.name)
        if name is None:
            return
        try:
            rename_profile(self.profile.name, name)
        except OSError as error:
            QMessageBox.information(self, "Rename profile", f"The profile could not be renamed ({error.strerror or type(error).__name__}).")
            return
        if self.followed == self.profile.name:
            self.followed = name
        self.profile = None
        self.fill_names(name)

    def delete_current(self) -> None:
        if self.profile is None:
            return
        answer = QMessageBox.question(self, "Delete profile", f"Delete the profile {self.profile.name}?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            delete_profile(self.profile.name)
        except OSError as error:
            QMessageBox.information(self, "Delete profile", f"The profile could not be deleted ({error.strerror or type(error).__name__}).")
            return
        if self.followed == self.profile.name:
            self.followed = None
        self.profile = None
        self.dirty = False
        self.fill_names("")

    # --- editing ------------------------------------------------------------------------------------------------------------------

    def field_changed(self, key: str, value: FieldValue) -> None:
        if self.profile is None:
            return
        for window, keys in self.window_keys.items():  # a change outside an open window survives that window's Cancel (D-015)
            if window in self._was_dirty and key not in keys:
                self._was_dirty[window] = True
        self.profile.set(key, value)
        show_what_applies(self.editors, self.current)  # only the box of the chosen answer stands on the line (D-018 item 16)
        if key == "grid_mode":
            self.show_matrix_section()
        self.dirty = True
        self.update_buttons()

    def show_matrix_section(self) -> None:
        """Only the chosen Matrix Type's section is shown; the other types keep their values in the profile (D-015)."""
        mode = self.profile.text("grid_mode") if self.profile is not None else BY_KEY["grid_mode"].default
        for name, box in self.matrix_boxes.items():
            box.setVisible(name == mode)

    def update_buttons(self) -> None:
        has = self.profile is not None
        for widget in (self.copy_button, self.rename_button, self.delete_button, self.export_button, self.preview_button, self.options,
                       *(window.content for window in self.windows.values()), *self.window_buttons.values()):
            widget.setEnabled(has)
        self.save_button.setEnabled(has)  # OK keeps the profile and closes, also when nothing was changed
        self.preview_button.setEnabled(has and self._preview is None)

    def keep_and_close(self) -> None:
        """OK: the profile being edited is written and the window closes. A smaller window that still stands open was never
        answered, so what was changed in it goes back first: a change there counts when its own OK is pressed (D-015)."""
        for window, shown in self.windows.items():
            if shown.isVisible():
                shown.reject()  # puts its own fields back and closes it
                self._kept.pop(window, None)
                self._was_dirty.pop(window, None)
        if not self.dirty:  # nothing was changed: a profile that loaded with fallback values is not written over by an OK
            self.close()
            return
        if self.save():
            self.close()

    def leave_without_saving(self) -> None:
        """Cancel, and the window's own cross: the window closes and nothing of what was edited here is written — also not the
        changes made in the smaller windows, for those only changed the profile in hand, never the file (D-015)."""
        self.dirty = False  # nothing is asked and nothing is written: the person said to throw the changes away
        self.close()

    def save(self) -> bool:
        if self.profile is None:
            return True
        try:
            save_profile(self.profile)
        except (OSError, ValueError) as error:
            QMessageBox.information(self, "Save profile", f"The profile could not be saved ({error}).")
            return False
        self.dirty = False
        self.update_buttons()
        return True

    # --- preview ------------------------------------------------------------------------------------------------------------------

    def ask_preview(self) -> None:
        patterns = " ".join(f"*{suffix}" for suffix in sorted(KNOWN_EXTENSIONS))
        name = ask_open_file(self, "Preview a video", self.settings.last_folder, f"Videos ({patterns});;All files (*)")
        if name:
            self.preview(Path(name))

    def preview(self, video: Path) -> None:
        if self.profile is None or self._preview is not None:
            return
        later = not_yet_working(self.profile, self.settings.program)
        if later:
            QMessageBox.information(self, "Not available yet", "These settings take effect in a later version:\n\n" + "\n".join(later))
            return
        profile = self.profile.copy(self.profile.name)

        def sheet(path: Video, cancelled: threading.Event, run: BackgroundRun) -> object:
            return make_sheet_image(path, profile, cancelled, lambda video, done, total: run.progress.emit(str(video), done, total))

        self._preview = BackgroundRun([video], sheet, 1)
        self._preview.progress.connect(self.preview_progress)
        self._preview.finished.connect(self.preview_ready)
        self._preview.all_done.connect(self.preview_done)
        self.say("Preview: reading the video…")
        self.update_buttons()
        self._preview.start()

    def preview_progress(self, path: str, done: int, total: int) -> None:
        self.say(f"Preview: frame {done} of {total}…")

    def preview_ready(self, path: str, value: object, error: str) -> None:
        if not self.isVisible():
            return  # the editor closed while the preview was being made
        if isinstance(value, Sheet):
            self.say("")
            self.last_preview = PreviewDialog(value, Path(path).name, self)
            self.last_preview.show()
        else:
            self.say(f"The preview could not be made: {error}")

    def preview_done(self) -> None:
        self._preview = None
        self.update_buttons()

    # --- closing ------------------------------------------------------------------------------------------------------------------

    @override
    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._settled:  # its natural size: the profile list, the groups without scrolling, the buttons below them
            self._settled = True
            measured = QSize()
            for _ in range(LAYOUT_ROUNDS):  # nested groups pass their shown sizes up one level per round, until nothing changes
                QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
                if self.options.sizeHint() == measured:
                    break
                measured = self.options.sizeHint()
            for policy in (Qt.ScrollBarPolicy.ScrollBarAlwaysOff, Qt.ScrollBarPolicy.ScrollBarAsNeeded):
                # bars shown at the first, smaller size would stay: with them the room is just too small; checked again without them
                self.options_scroll.setHorizontalScrollBarPolicy(policy)
                self.options_scroll.setVerticalScrollBarPolicy(policy)
                if policy is Qt.ScrollBarPolicy.ScrollBarAlwaysOff:
                    floor = self.natural_size().boundedTo(self.room_on_screen())
                    self.setMinimumSize(floor)  # never dragged down to where the groups would scroll, unless the screen is smaller
                    if self._natural_on_show:
                        self.resize(floor)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        self.dirty = False  # the cross does what Cancel does: nothing of this visit is written (D-015)
        for window in self.windows.values():
            window.close()  # a smaller window is a window of its own: it would stay open, editing a profile nobody saves
        if self.last_preview is not None:
            self.last_preview.close()
        if self._preview is not None:
            self._preview.cancel()
            self._preview.wait(10)
        self.settings.profile_window_geometry = bytes(self.saveGeometry().toBase64().data()).decode()
        self.settings.profile_window_layout = WINDOW_LAYOUT
        event.accept()

    @override
    def reject(self) -> None:
        self.close()
