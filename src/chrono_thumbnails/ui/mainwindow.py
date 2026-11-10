"""The main window, laid out as the reference program's (decisions D-015, D-017): Profiles, Environment and Settings on the left, Done with
the progress bar below the queue of videos with its arrows, Add Folders and Add Files below that, and the profile, the videos at the same time,
Start and Cancel."""
import threading
from pathlib import Path
from typing import override

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QCloseEvent, QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
                               QMainWindow, QMessageBox, QProgressBar, QPushButton, QSpinBox, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from chrono_thumbnails.config.fields import ENVIRONMENT, SETTINGS
from chrono_thumbnails.config.profile import Profile, list_profiles, load_profile, save_profile
from chrono_thumbnails.config.settings import ProgramSettings, Settings, load_settings, save_settings
from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.engine.filelist import VIDEO_SUFFIXES, collect_videos, is_video_name
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.ui.optionwindows import SettingsWindow
from chrono_thumbnails.ui.profileeditor import ProfileEditor
from chrono_thumbnails.ui.runner import BackgroundRun
from chrono_thumbnails.ui.sheet import clock
from chrono_thumbnails.ui.sheetjob import SheetResult, make_sheet, not_yet_working

# --- Version ------------------------------------------------------------
__version__ = "mainwindow.py 0.0.11"

# --- Version history ----------------------------------------------------
# v0.0.11: The progress bar has no box of its own; it sits in the list's column of the Items section, exactly as wide as the list
# v0.0.5: The project is called Chrono Thumbnails
# v0.0.8: The Done box has the width of the list, in its column
# v0.0.7: The Done box sits below the Items list (D-017)
# v0.0.6: Profiles, Environment and Settings on the left, three separate windows; no Quick Settings; the Add row below the list (D-017)
# v0.0.4: The layout of the reference program, with Options, Environment, the Done box, Items: N and the Quick Settings
# v0.0.3: Files and folders dropped on the window are added; a drop during a run is not taken
# v0.0.2: Every add reads its lengths to the end; separate selected rows move correctly; the chosen profile stays after editing
# v0.0.1: Initial

NAME, FOLDER, LENGTH, SIZE, STATUS = range(5)
DEFAULT_PROFILE = "Default"
DROP_MARK = "QTreeWidget { border: 2px solid palette(highlight); }"  # the list shows that a drag will be taken


def size_text(size: int) -> str:
    return f"{size / 1024 ** 2:.1f} MB" if size >= 1024 ** 2 else f"{size / 1024:.0f} KB"


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Chrono Thumbnails")
        self.settings: Settings = load_settings()
        self._run: BackgroundRun | None = None
        self._length_runs: list[BackgroundRun] = []  # one per add; none stops another, so every added video gets its length
        self._items: dict[str, QTreeWidgetItem] = {}
        self._finished = 0

        self.add_folders_button = QPushButton("Add Folders")
        self.add_files_button = QPushButton("Add Files")
        self.subfolders_box = QCheckBox("Include subfolders")
        self.subfolders_box.setChecked(self.settings.include_subfolders)
        self.subfolders_box.setToolTip("Add Folders and dropped folders: also the videos in their subfolders")
        add_row = QHBoxLayout()
        for widget in (self.add_folders_button, self.add_files_button, self.subfolders_box):
            add_row.addWidget(widget)
        add_row.addStretch()

        self.progress = QProgressBar()
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.done_label = QLabel("Done")
        done_column = QVBoxLayout()  # no margins of its own, so the bar fills the list's column edge to edge
        done_column.setContentsMargins(0, 0, 0, 0)
        done_column.addWidget(self.done_label)
        done_column.addWidget(self.progress)
        done_column.addWidget(self.message)

        self.queue = QTreeWidget()
        self.queue.setHeaderLabels(["Name", "Folder", "Length", "Size", "Status"])
        self.queue.setRootIsDecorated(False)
        self.queue.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.queue.header().setSectionResizeMode(NAME, QHeaderView.ResizeMode.Interactive)
        self.queue.header().setStretchLastSection(True)
        self.queue.setColumnWidth(NAME, 320)
        self.queue.setColumnWidth(FOLDER, 320)
        self.up_button = QPushButton("↑")
        self.up_button.setToolTip("Move up")
        self.down_button = QPushButton("↓")
        self.down_button.setToolTip("Move down")
        self.remove_button = QPushButton("Remove")
        self.clear_button = QPushButton("Clear")
        arrows = QVBoxLayout()
        for button in (self.up_button, self.down_button, self.remove_button, self.clear_button):
            arrows.addWidget(button)
        arrows.addStretch()
        self.items_box = QGroupBox("Items: 0")
        items_layout = QGridLayout(self.items_box)  # the progress bar shares the list's column, so both have the same width
        items_layout.addWidget(self.queue, 0, 0)
        items_layout.addLayout(arrows, 0, 1)
        items_layout.addLayout(done_column, 1, 0)

        self.profiles_button = QPushButton("Profiles")
        self.profiles_button.setToolTip("The profiles and the look of their sheets")
        self.environment_button = QPushButton("Environment")
        self.environment_button.setToolTip("Where and under what name the sheets are saved; the same for every profile")
        self.settings_button = QPushButton("Settings")
        self.settings_button.setToolTip("The former Quick Settings; the same for every profile")
        side = QVBoxLayout()
        side.addWidget(self.profiles_button)
        side.addWidget(self.environment_button)
        side.addWidget(self.settings_button)
        side.addStretch()

        self.profile_box = QComboBox()
        self.profile_box.setToolTip("The profile used for every video in the run")
        self.start_button = QPushButton("Start")
        self.cancel_button = QPushButton("Cancel")
        bottom = QHBoxLayout()
        self.parallel_box = QSpinBox()
        self.parallel_box.setRange(1, 1024)
        self.parallel_box.setValue(self.settings.parallel_videos)
        self.parallel_box.setToolTip("How many videos are worked on at the same time")
        for widget in (QLabel("Profile:"), self.profile_box, QLabel("Videos at the same time:"), self.parallel_box):
            bottom.addWidget(widget)
        bottom.addStretch()
        bottom.addWidget(self.start_button)
        bottom.addWidget(self.cancel_button)

        main = QVBoxLayout()
        main.addWidget(self.items_box, 1)
        main.addLayout(add_row)
        main.addLayout(bottom)
        layout = QHBoxLayout()
        layout.addLayout(side)
        layout.addLayout(main, 1)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.add_folders_button.clicked.connect(self.ask_folders)
        self.add_files_button.clicked.connect(self.ask_files)
        self.remove_button.clicked.connect(self.remove_selected)
        self.clear_button.clicked.connect(self.clear_queue)
        self.up_button.clicked.connect(lambda: self.move_selected(-1))
        self.down_button.clicked.connect(lambda: self.move_selected(1))
        self.profiles_button.clicked.connect(lambda: self.edit_profiles())
        self.environment_button.clicked.connect(lambda: self.edit_settings(ENVIRONMENT))
        self.settings_button.clicked.connect(lambda: self.edit_settings(SETTINGS))
        self.start_button.clicked.connect(self.start)
        self.cancel_button.clicked.connect(self.cancel)
        self.queue.itemSelectionChanged.connect(self.update_buttons)
        self.setAcceptDrops(True)  # the list takes no drops of its own, so a drop anywhere in the window comes here

        self.fill_profiles(self.settings.last_profile)
        if self.settings.main_window_geometry:
            self.restoreGeometry(QByteArray.fromBase64(self.settings.main_window_geometry.encode()))
        else:
            self.resize(1200, 700)
        self.update_buttons()

    # --- profiles -----------------------------------------------------------------------------------------------------------------

    def fill_profiles(self, chosen: str) -> None:
        names = list_profiles()
        if not names:
            try:
                save_profile(Profile(DEFAULT_PROFILE))
            except OSError as error:
                self.show_message(f"The default profile could not be saved ({error.strerror or type(error).__name__}).")
            names = list_profiles() or [DEFAULT_PROFILE]
        self.profile_box.clear()
        self.profile_box.addItems(names)
        if chosen in names:
            self.profile_box.setCurrentText(chosen)

    def edit_profiles(self) -> None:
        chosen = self.profile_box.currentText()
        editor = ProfileEditor(chosen, self.settings, self)
        editor.exec()
        self.fill_profiles(editor.followed or "")  # the choice stays and follows a rename; a deleted one gives the first

    def edit_settings(self, which: str) -> None:
        """Environment or Settings: each window edits only its own settings (D-017)."""
        window = SettingsWindow(self.settings, self, which)
        window.exec()
        window.deleteLater()

    # --- the queue ----------------------------------------------------------------------------------------------------------------

    def ask_folders(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Add a folder", self.settings.last_folder)
        if folder:
            self.settings.last_folder = folder
            self.add_videos([], [Path(folder)])

    def ask_files(self) -> None:
        patterns = " ".join(f"*{suffix}" for suffix in sorted(VIDEO_SUFFIXES))
        files, _ = QFileDialog.getOpenFileNames(self, "Add videos", self.settings.last_folder, f"Videos ({patterns});;All files (*)")
        if files:
            self.settings.last_folder = str(Path(files[0]).parent)
            self.add_videos([Path(name) for name in files], [])

    def add_videos(self, files: list[Path], folders: list[Path], skipped: tuple[str, ...] = ()) -> None:
        found = collect_videos(files, folders, self.subfolders_box.isChecked())
        added: list[Path] = []
        for path in found.videos:
            if str(path) in self._items:
                continue
            item = QTreeWidgetItem([path.name, str(path.parent), "", "", "Waiting"])
            item.setData(NAME, Qt.ItemDataRole.UserRole, str(path))
            try:
                item.setText(SIZE, size_text(path.stat().st_size))
            except OSError:
                item.setText(SIZE, "?")
            self.queue.addTopLevelItem(item)
            self._items[str(path)] = item
            added.append(path)
        problems = [*skipped, *found.problems] or ([] if found.videos else ["No videos were found there."])
        self.show_message("\n".join(problems))
        self.read_lengths(added)
        self.update_buttons()

    def read_lengths(self, paths: list[Path]) -> None:
        if not paths:
            return

        def length(path: Path, cancelled: threading.Event, run: BackgroundRun) -> object:
            return probe_video(path)

        run = BackgroundRun(paths, length, max(2, self.parallel_videos()))
        run.finished.connect(self.show_length)
        run.all_done.connect(lambda: self._length_runs.remove(run) if run in self._length_runs else None)
        self._length_runs.append(run)
        run.start()

    def show_length(self, path: str, value: object, error: str) -> None:
        item = self._items.get(path)
        if item is not None and not item.text(LENGTH):
            item.setText(LENGTH, clock(value.duration_seconds) if isinstance(value, VideoInfo) else "unreadable")

    def selected_rows(self) -> list[int]:
        return sorted(self.queue.indexOfTopLevelItem(item) for item in self.queue.selectedItems())

    def remove_selected(self) -> None:
        for row in reversed(self.selected_rows()):
            item = self.queue.takeTopLevelItem(row)
            if item is not None:
                self._items.pop(str(item.data(NAME, Qt.ItemDataRole.UserRole)), None)
        self.update_buttons()

    def clear_queue(self) -> None:
        self.queue.clear()
        self._items.clear()
        self.update_buttons()

    def move_selected(self, step: int) -> None:
        """Every selected row one place up (step -1) or down (step 1), unless the row next to it is selected and cannot move either."""
        items = [self.queue.topLevelItem(row) for row in range(self.queue.topLevelItemCount())]
        order = [item for item in items if item is not None]
        chosen = [item.isSelected() for item in order]
        indexes = range(1, len(order)) if step < 0 else range(len(order) - 2, -1, -1)
        for index in indexes:
            other = index + step
            if chosen[index] and not chosen[other]:
                order[index], order[other] = order[other], order[index]
                chosen[index], chosen[other] = chosen[other], chosen[index]
        self.queue.blockSignals(True)
        while self.queue.topLevelItemCount():
            self.queue.takeTopLevelItem(0)
        self.queue.addTopLevelItems(order)
        for item, selected in zip(order, chosen):
            item.setSelected(selected)
        self.queue.blockSignals(False)
        self.update_buttons()

    def queued_paths(self) -> list[Path]:
        paths: list[Path] = []
        for row in range(self.queue.topLevelItemCount()):
            item = self.queue.topLevelItem(row)
            if item is not None:
                paths.append(Path(str(item.data(NAME, Qt.ItemDataRole.UserRole))))
        return paths

    # --- dropping files and folders ------------------------------------------------------------------------------------------------

    def dropped_paths(self, event: QDragEnterEvent | QDropEvent) -> list[Path]:
        """The files and folders on this computer in a drag; empty during a run, because a run's queue is fixed."""
        if self.running() or not event.mimeData().hasUrls():
            return []
        return [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile() and url.toLocalFile()]

    def show_drop_mark(self, shown: bool) -> None:
        self.queue.setStyleSheet(DROP_MARK if shown else "")

    @override
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self.dropped_paths(event):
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
        if not paths:
            event.ignore()
            return
        event.acceptProposedAction()
        folders = [path for path in paths if path.is_dir()]
        files = [path for path in paths if not path.is_dir() and is_video_name(path)]
        skipped = tuple(f"{path.name}: not a video" for path in paths if not path.is_dir() and not is_video_name(path))
        existing = next((path for path in paths if path.exists()), None)  # a missing file or a link to nowhere is no place to open next
        if existing is not None:
            self.settings.last_folder = str(existing if existing.is_dir() else existing.parent)
        self.add_videos(files, folders, skipped)

    # --- the run ------------------------------------------------------------------------------------------------------------------

    def parallel_videos(self) -> int:
        return self.parallel_box.value()

    def running(self) -> bool:
        return self._run is not None

    def update_buttons(self) -> None:
        running = self.running()
        has_rows = self.queue.topLevelItemCount() > 0
        selected = bool(self.queue.selectedItems())
        for button, usable in ((self.add_folders_button, not running), (self.add_files_button, not running), (self.subfolders_box, not running),
                               (self.remove_button, selected and not running), (self.clear_button, has_rows and not running),
                               (self.up_button, selected and not running), (self.down_button, selected and not running),
                               (self.profile_box, not running), (self.profiles_button, not running), (self.environment_button, not running),
                               (self.settings_button, not running), (self.parallel_box, not running),
                               (self.start_button, has_rows and not running), (self.cancel_button, running)):
            button.setEnabled(usable)
        self.items_box.setTitle(f"Items: {self.queue.topLevelItemCount()}")

    def show_message(self, text: str) -> None:
        self.message.setText(text)
        self.message.setVisible(bool(text))

    def start(self) -> None:
        loaded = load_profile(self.profile_box.currentText())
        profile = loaded.profile
        program = ProgramSettings(dict(self.settings.program.values))  # a copy: the run keeps its settings while the window may change them
        later = not_yet_working(profile, program)
        if later:
            QMessageBox.information(self, "Not available yet", "These settings take effect in a later version:\n\n" + "\n".join(later)
                                    + "\n\nChoose other settings in Profiles or Settings to make sheets now.")
            return
        paths = self.queued_paths()
        for path in paths:
            self._items[str(path)].setText(STATUS, "Waiting")
        self._finished = 0
        self.progress.setRange(0, len(paths))
        self.progress.setValue(0)
        self.show_message("\n".join(loaded.problems))

        def sheet(path: Path, cancelled: threading.Event, run: BackgroundRun) -> object:
            return make_sheet(path, profile, program, cancelled, lambda video, done, total: run.progress.emit(str(video), done, total))

        self._run = BackgroundRun(paths, sheet, self.parallel_videos())
        self._run.started.connect(self.video_started)
        self._run.progress.connect(self.video_progress)
        self._run.finished.connect(self.video_finished)
        self._run.all_done.connect(self.run_finished)
        self.update_buttons()
        self._run.start()

    def video_started(self, path: str) -> None:
        self.set_status(path, "Busy")

    def video_progress(self, path: str, done: int, total: int) -> None:
        self.set_status(path, f"Busy: frame {done} of {total}")

    def set_status(self, path: str, text: str) -> None:
        item = self._items.get(path)
        if item is not None:
            item.setText(STATUS, text)

    def video_finished(self, path: str, value: object, error: str) -> None:
        if isinstance(value, SheetResult):
            self.set_status(path, f"Skipped: {value.output.name} already exists" if value.skipped else f"Done: {value.output.name}")
        elif error == "cancelled":
            self.set_status(path, "Cancelled")
        else:
            self.set_status(path, f"Failed: {error}")
        self._finished += 1
        self.progress.setValue(self._finished)

    def run_finished(self) -> None:
        cancelled = self._run is not None and self._run.cancelled.is_set()
        self._run = None
        for path in self.queued_paths():
            item = self._items[str(path)]
            if item.text(STATUS) == "Waiting" and cancelled:
                item.setText(STATUS, "Not started (cancelled)")
        self.update_buttons()

    def cancel(self) -> None:
        if self._run is not None:
            self._run.cancel()
            self.cancel_button.setEnabled(False)

    # --- closing ------------------------------------------------------------------------------------------------------------------

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        if self._run is not None:
            answer = QMessageBox.question(self, "Sheets are being made", "Stop making sheets and close?")
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self._run.cancel()
            self._run.wait(30)
        for run in self._length_runs:
            run.cancel()
        self.settings.include_subfolders = self.subfolders_box.isChecked()
        self.settings.last_profile = self.profile_box.currentText()
        self.settings.parallel_videos = self.parallel_box.value()
        self.settings.main_window_geometry = bytes(self.saveGeometry().toBase64().data()).decode()
        try:
            save_settings(self.settings)
        except OSError:
            pass  # the settings are a convenience; closing never fails on them
        event.accept()
