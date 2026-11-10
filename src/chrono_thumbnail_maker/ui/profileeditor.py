"""The profile editor (decision D-008): the list of profiles with New, Copy, Rename and Delete, and every field of fields.py on tabs,
built from that list. A field that takes effect in a later version says so in its hover text. Preview makes the sheet of one video
with the settings on screen, saved or not."""
import threading
from collections.abc import Callable
from pathlib import Path
from typing import override

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QCloseEvent, QColor, QFont, QPixmap
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFontComboBox, QFormLayout, QGroupBox,
                               QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton, QScrollArea, QSpinBox,
                               QTabWidget, QVBoxLayout, QWidget)

from chrono_thumbnail_maker.config.fields import FIELDS, TABS, Field, FieldValue, Kind
from chrono_thumbnail_maker.config.profile import (Profile, delete_profile, file_of, list_profiles, load_profile, rename_profile, save_profile,
                                                   valid_name)
from chrono_thumbnail_maker.config.settings import Settings
from chrono_thumbnail_maker.engine.filelist import VIDEO_SUFFIXES
from chrono_thumbnail_maker.ui.runner import BackgroundRun
from chrono_thumbnail_maker.ui.sheetjob import Sheet, make_sheet_image, not_yet_working

# --- Version ------------------------------------------------------------
__version__ = "profileeditor.py 0.0.2"

# --- Version history ----------------------------------------------------
# v0.0.2: Discard really goes back to the saved profile; the main window's profile is followed through renames and deletes; no preview after closing
# v0.0.1: Initial

LATER_HOVER = "Takes effect in a later version."
WIDE = 1_000_000_000  # the spin boxes' range: the program sets no limits of its own (D-007)


class ColourButton(QPushButton):
    def __init__(self, on_change: Callable[[str], None]) -> None:
        super().__init__()
        self._colour = "#000000"
        self._on_change = on_change
        self.clicked.connect(self.choose)

    def set_colour(self, colour: str) -> None:
        self._colour = colour
        self.setText(colour)
        self.setStyleSheet(f"background-color: {colour}; color: {'#000000' if QColor(colour).lightness() > 127 else '#ffffff'};")

    def colour(self) -> str:
        return self._colour

    def choose(self) -> None:
        chosen = QColorDialog.getColor(QColor(self._colour), self, "Choose a colour")
        if chosen.isValid():
            self.set_colour(chosen.name())
            self._on_change(self._colour)


class FieldEditor:
    """One field's widget, with a way to show a value and to report a change."""

    def __init__(self, spec: Field, on_change: Callable[[str, FieldValue], None]) -> None:
        self.spec = spec
        self.widget: QWidget
        self._show: Callable[[FieldValue], None]
        def changed(value: FieldValue) -> None:
            on_change(spec.key, value)

        match spec.kind:
            case Kind.BOOL:
                box = QCheckBox()
                box.toggled.connect(changed)

                def show_bool(value: FieldValue) -> None:
                    box.setChecked(bool(value))

                self.widget, self._show = box, show_bool
            case Kind.INT:
                spin = QSpinBox()
                spin.setRange(-WIDE, WIDE)
                spin.valueChanged.connect(changed)

                def show_int(value: FieldValue) -> None:
                    spin.setValue(int(value))

                self.widget, self._show = spin, show_int
            case Kind.FLOAT:
                number = QDoubleSpinBox()
                number.setRange(-WIDE, WIDE)
                number.setDecimals(2)
                number.valueChanged.connect(changed)

                def show_float(value: FieldValue) -> None:
                    number.setValue(float(value))

                self.widget, self._show = number, show_float
            case Kind.CHOICE:
                combo = QComboBox()
                for value, text in spec.choices:
                    combo.addItem(text, value)

                def chosen(index: int) -> None:
                    changed(str(combo.itemData(index)))

                def show_choice(value: FieldValue) -> None:
                    combo.setCurrentIndex(max(0, combo.findData(value)))

                combo.currentIndexChanged.connect(chosen)
                self.widget, self._show = combo, show_choice
            case Kind.COLOUR:
                button = ColourButton(changed)

                def show_colour(value: FieldValue) -> None:
                    button.set_colour(str(value))

                self.widget, self._show = button, show_colour
            case Kind.FONT:
                fonts = QFontComboBox()

                def font_chosen(font: QFont) -> None:
                    changed(font.family())

                def show_font(value: FieldValue) -> None:
                    fonts.setCurrentFont(QFont(str(value)))

                fonts.currentFontChanged.connect(font_chosen)
                self.widget, self._show = fonts, show_font
            case Kind.TEXT | Kind.PATH:
                line = QLineEdit()
                line.textChanged.connect(changed)

                def show_text(value: FieldValue) -> None:
                    line.setText(str(value))

                self._show = show_text
                if spec.kind is Kind.TEXT:
                    self.widget = line
                else:
                    browse = QPushButton("Browse…")
                    browse.clicked.connect(lambda: self._browse(line))
                    row = QWidget()
                    layout = QHBoxLayout(row)
                    layout.setContentsMargins(0, 0, 0, 0)
                    layout.addWidget(line)
                    layout.addWidget(browse)
                    self.widget = row
        hover = " ".join(part for part in (spec.hover, "" if spec.takes_effect else LATER_HOVER) if part)
        self.widget.setToolTip(hover)

    def _browse(self, line: QLineEdit) -> None:
        name, _ = QFileDialog.getOpenFileName(self.widget, "Choose a picture", line.text(), "Pictures (*.png *.jpg *.jpeg *.bmp *.webp);;All files (*)")
        if name:
            line.setText(name)

    def show(self, value: FieldValue) -> None:
        self.widget.blockSignals(True)
        for child in self.widget.findChildren(QWidget):
            child.blockSignals(True)
        try:
            self._show(value)
        finally:
            self.widget.blockSignals(False)
            for child in self.widget.findChildren(QWidget):
                child.blockSignals(False)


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
        left = QVBoxLayout()
        left.addWidget(self.names)
        buttons = QHBoxLayout()
        for button in (self.new_button, self.copy_button, self.rename_button, self.delete_button):
            buttons.addWidget(button)
        left.addLayout(buttons)

        self.tabs = QTabWidget()
        self.editors: dict[str, FieldEditor] = {}
        for tab in TABS:
            page = QWidget()
            page_layout = QVBoxLayout(page)
            groups: dict[str, QFormLayout] = {}
            for spec in (spec for spec in FIELDS if spec.tab == tab):
                if spec.group not in groups:
                    box = QGroupBox(spec.group)
                    groups[spec.group] = QFormLayout(box)
                    page_layout.addWidget(box)
                editor = FieldEditor(spec, self.field_changed)
                label = QLabel(spec.label + ("" if spec.takes_effect else " (later version)"))
                label.setToolTip(editor.widget.toolTip())
                groups[spec.group].addRow(label, editor.widget)
                self.editors[spec.key] = editor
            page_layout.addStretch()
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.tabs.addTab(scroll, tab)

        self.problems = QLabel()
        self.problems.setWordWrap(True)
        self.preview_button = QPushButton("Preview…")
        self.preview_button.setToolTip("Make the sheet of one video with these settings, without saving it")
        self.save_button = QPushButton("Save")
        self.close_button = QPushButton("Close")
        bottom = QHBoxLayout()
        bottom.addWidget(self.preview_button)
        bottom.addStretch()
        bottom.addWidget(self.save_button)
        bottom.addWidget(self.close_button)
        right = QVBoxLayout()
        right.addWidget(self.tabs)
        right.addWidget(self.problems)
        right.addLayout(bottom)
        layout = QHBoxLayout(self)
        layout.addLayout(left, 1)
        layout.addLayout(right, 4)

        self.new_button.clicked.connect(self.new_profile)
        self.copy_button.clicked.connect(self.copy_profile)
        self.rename_button.clicked.connect(self.rename_current)
        self.delete_button.clicked.connect(self.delete_current)
        self.preview_button.clicked.connect(self.ask_preview)
        self.save_button.clicked.connect(self.save)
        self.close_button.clicked.connect(self.close)
        self.names.currentTextChanged.connect(self.switch_to)

        if settings.editor_window_geometry:
            self.restoreGeometry(QByteArray.fromBase64(settings.editor_window_geometry.encode()))
        else:
            self.resize(1100, 750)
        self.fill_names(chosen)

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
        loaded = load_profile(name)
        self.profile = loaded.profile
        for key, editor in self.editors.items():
            editor.show(self.profile.values[key])
        self.problems.setText("\n".join(loaded.problems))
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

    def ask_name(self, title: str, start: str) -> str | None:
        while True:
            name, accepted = QInputDialog.getText(self, title, "Profile name:", text=start)
            if not accepted:
                return None
            if not valid_name(name):
                QMessageBox.information(self, title, "A profile name cannot be empty, start or end with a space, start with a dot, or hold a slash.")
            elif file_of(name).exists():
                QMessageBox.information(self, title, f"A profile named {name} already exists.")
            else:
                return name
            start = name

    def _create(self, profile: Profile) -> None:
        try:
            save_profile(profile)
        except OSError as error:
            QMessageBox.information(self, "Profiles", f"The profile could not be saved ({error.strerror or type(error).__name__}).")
            return
        self.dirty = False
        self.profile = None
        self.fill_names(profile.name)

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
        self.profile.set(key, value)
        self.dirty = True
        self.update_buttons()

    def update_buttons(self) -> None:
        has = self.profile is not None
        for button in (self.copy_button, self.rename_button, self.delete_button, self.preview_button, self.tabs):
            button.setEnabled(has)
        self.save_button.setEnabled(has and self.dirty)
        self.preview_button.setEnabled(has and self._preview is None)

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
        patterns = " ".join(f"*{suffix}" for suffix in sorted(VIDEO_SUFFIXES))
        name, _ = QFileDialog.getOpenFileName(self, "Preview a video", self.settings.last_folder, f"Videos ({patterns});;All files (*)")
        if name:
            self.preview(Path(name))

    def preview(self, video: Path) -> None:
        if self.profile is None or self._preview is not None:
            return
        later = not_yet_working(self.profile)
        if later:
            QMessageBox.information(self, "Not available yet", "These settings take effect in a later version:\n\n" + "\n".join(later))
            return
        profile = self.profile.copy(self.profile.name)

        def sheet(path: Path, cancelled: threading.Event, run: BackgroundRun) -> object:
            return make_sheet_image(path, profile, cancelled, lambda video, done, total: run.progress.emit(str(video), done, total))

        self._preview = BackgroundRun([video], sheet, 1)
        self._preview.progress.connect(self.preview_progress)
        self._preview.finished.connect(self.preview_ready)
        self._preview.all_done.connect(self.preview_done)
        self.problems.setText("Preview: reading the video…")
        self.update_buttons()
        self._preview.start()

    def preview_progress(self, path: str, done: int, total: int) -> None:
        self.problems.setText(f"Preview: frame {done} of {total}…")

    def preview_ready(self, path: str, value: object, error: str) -> None:
        if not self.isVisible():
            return  # the editor closed while the preview was being made
        if isinstance(value, Sheet):
            self.problems.setText("")
            self.last_preview = PreviewDialog(value, Path(path).name, self)
            self.last_preview.show()
        else:
            self.problems.setText(f"The preview could not be made: {error}")

    def preview_done(self) -> None:
        self._preview = None
        self.update_buttons()

    # --- closing ------------------------------------------------------------------------------------------------------------------

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        if not self.settle_changes():
            event.ignore()
            return
        if self._preview is not None:
            self._preview.cancel()
            self._preview.wait(10)
        self.settings.editor_window_geometry = bytes(self.saveGeometry().toBase64().data()).decode()
        event.accept()

    @override
    def reject(self) -> None:
        self.close()
