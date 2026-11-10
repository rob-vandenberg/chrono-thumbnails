import threading
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QCheckBox, QMessageBox, QSpinBox, QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnail_maker.config.fields import FIELDS
from chrono_thumbnail_maker.config.profile import Profile, list_profiles, load_profile, save_profile
from chrono_thumbnail_maker.config.settings import Settings
from chrono_thumbnail_maker.engine.jobs import Cancelled
from chrono_thumbnail_maker.ui import mainwindow, profileeditor
from chrono_thumbnail_maker.ui.mainwindow import MainWindow
from chrono_thumbnail_maker.ui.profileeditor import LATER_HOVER, ProfileEditor
from chrono_thumbnail_maker.ui.sheetjob import SheetResult
from tests.conftest import VideoSamples
from tests.ui.test_ui_sheet import fast_profile

# --- Version ------------------------------------------------------------
__version__ = "test_ui_windows.py 0.0.3"

# --- Version history ----------------------------------------------------
# v0.0.3: Dropping files and folders: subfolders, skipped files, each video once, nothing during a run, the drop mark
# v0.0.2: The chosen profile through renames, re-created names and deletes; lengths of every add, moving separate rows, copy after discard, the chosen profile after editing, no late preview
# v0.0.1: Initial


class Answers:
    """Answers every message box a test causes, and remembers them."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, answer: QMessageBox.StandardButton) -> None:
        self.shown: list[str] = []
        self.answer = answer

        def information(parent: QWidget | None, title: str, text: str) -> QMessageBox.StandardButton:
            self.shown.append(text)
            return QMessageBox.StandardButton.Ok

        def question(parent: QWidget | None, title: str, text: str, buttons: object = None) -> QMessageBox.StandardButton:
            self.shown.append(text)
            return self.answer

        monkeypatch.setattr(QMessageBox, "information", information)
        monkeypatch.setattr(QMessageBox, "question", question)


def window_with_videos(qtbot: QtBot, videos: list[Path]) -> MainWindow:
    save_profile(fast_profile())
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    window.add_videos(videos, [])
    return window


def test_a_first_start_makes_the_default_profile(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    assert list_profiles() == ["Default"]
    assert not window.start_button.isEnabled() and not window.cancel_button.isEnabled()


def test_a_run_makes_a_sheet_per_video_and_a_bad_video_fails_alone(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    videos = []
    for name, source in (("a.mp4", test_videos.plain), ("b.mp4", test_videos.rotated[180]), ("c.mp4", test_videos.broken)):
        (tmp_path / name).write_bytes(source.read_bytes())
        videos.append(tmp_path / name)
    window = window_with_videos(qtbot, videos)
    qtbot.waitUntil(lambda: all(window._items[str(path)].text(mainwindow.LENGTH) for path in videos), timeout=10000)
    assert window._items[str(videos[2])].text(mainwindow.LENGTH) == "unreadable"
    window.start_button.click()
    assert window.cancel_button.isEnabled() and not window.start_button.isEnabled()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    statuses = [window._items[str(path)].text(mainwindow.STATUS) for path in videos]
    assert statuses[:2] == ["Done: a.jpg", "Done: b.jpg"]
    assert statuses[2].startswith("Failed: ")
    assert (tmp_path / "a.jpg").exists() and (tmp_path / "b.jpg").exists() and not (tmp_path / "c.jpg").exists()
    assert window.progress.value() == 3 and answers.shown == []


def test_a_profile_with_a_later_choice_starts_no_run(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    profile = fast_profile()
    profile.set("grid_mode", "simple")
    save_profile(profile)
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    window.add_videos([test_videos.plain], [])
    window.start_button.click()
    assert not window.running() and len(answers.shown) == 1


def test_the_queue_takes_each_video_once_and_moves_removes_and_clears(qtbot: QtBot, test_videos: VideoSamples) -> None:
    window = window_with_videos(qtbot, [test_videos.plain, test_videos.broken])
    window.add_videos([test_videos.plain], [test_videos.folder])
    names = [path.name for path in window.queued_paths()]
    assert names.count("plain.mp4") == 1 and len(names) == len(set(names))
    last = window.queue.topLevelItem(window.queue.topLevelItemCount() - 1)
    assert last is not None
    last.setSelected(True)
    window.up_button.click()
    assert window.queued_paths()[-2].name == last.text(mainwindow.NAME)
    window.remove_button.click()
    assert last.text(mainwindow.NAME) not in [path.name for path in window.queued_paths()]
    window.clear_button.click()
    assert window.queued_paths() == [] and not window.start_button.isEnabled()


def test_closing_during_a_run_asks_first(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = Answers(monkeypatch, QMessageBox.StandardButton.No)
    release = threading.Event()

    def held_sheet(video: Path, profile: Profile, cancelled: threading.Event, progress: object = None) -> SheetResult:
        release.wait(5)
        raise Cancelled

    monkeypatch.setattr(mainwindow, "make_sheet", held_sheet)
    window = window_with_videos(qtbot, [test_videos.plain])
    window.show()
    window.start_button.click()
    window.close()
    assert window.isVisible() and window.running() and len(answers.shown) == 1
    answers.answer = QMessageBox.StandardButton.Yes
    release.set()
    window.close()
    assert not window.isVisible() and len(answers.shown) == 2
    qtbot.waitUntil(lambda: not window.running(), timeout=5000)


def test_the_editor_has_every_field_and_marks_the_later_ones(qtbot: QtBot) -> None:
    # decision D-008: every field in the dialogs from the start
    save_profile(Profile("Mine"))
    editor = ProfileEditor("Mine", Settings())
    qtbot.addWidget(editor)
    assert set(editor.editors) == {spec.key for spec in FIELDS}
    for spec in FIELDS:
        assert (LATER_HOVER in editor.editors[spec.key].widget.toolTip()) == (not spec.takes_effect)


def test_an_edit_is_saved_and_a_switch_with_changes_asks(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Discard)
    save_profile(Profile("A"))
    save_profile(Profile("B"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    margin = editor.editors["margin"].widget
    assert isinstance(margin, QSpinBox)
    margin.setValue(12)
    assert editor.save_button.isEnabled()
    editor.save_button.click()
    assert load_profile("A").profile.values["margin"] == 12
    header = editor.editors["header_on"].widget
    assert isinstance(header, QCheckBox)
    header.setChecked(False)
    editor.names.setCurrentRow(1)
    assert len(answers.shown) == 1 and editor.current_name() == "B"
    assert load_profile("A").profile.values["header_on"] is True


def test_new_copy_rename_and_delete(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    names = iter(["New one", "Copied", "Renamed"])
    def typed_name(parent: QWidget, title: str, label: str, text: str = "") -> tuple[str, bool]:
        return next(names), True

    monkeypatch.setattr(profileeditor.QInputDialog, "getText", typed_name)
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.new_button.click()
    editor.copy_button.click()
    assert list_profiles() == ["A", "Copied", "New one"] and editor.current_name() == "Copied"
    editor.rename_button.click()
    assert list_profiles() == ["A", "New one", "Renamed"]
    editor.delete_button.click()
    assert list_profiles() == ["A", "New one"]


def test_the_preview_shows_a_sheet_without_saving(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    save_profile(fast_profile())
    editor = ProfileEditor("fast", Settings())
    qtbot.addWidget(editor)
    editor.show()
    folder = tmp_path / "videos"
    folder.mkdir()
    video = folder / "clip.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    editor.preview(video)
    qtbot.waitUntil(lambda: editor.last_preview is not None, timeout=10000)
    assert editor.last_preview is not None
    editor.last_preview.close()
    assert sorted(path.name for path in folder.iterdir()) == ["clip.mp4"]


def test_a_second_add_does_not_stop_the_lengths_of_the_first(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    first = []
    for number in range(6):
        first.append(tmp_path / f"{number}.mp4")
        first[-1].write_bytes(test_videos.plain.read_bytes())
    window = window_with_videos(qtbot, first)
    window.parallel_box.setValue(1)
    window.add_videos([test_videos.rotated[90]], [])
    qtbot.waitUntil(lambda: all(item.text(mainwindow.LENGTH) for item in window._items.values()), timeout=15000)


@pytest.mark.parametrize(("selected", "step", "expected"), [((1, 3), -1, "10324"), ((1, 3), 1, "02143"), ((0, 1, 3), -1, "01324"), ((3, 4), 1, "01234")])
def test_separate_selected_rows_each_move_one_place(qtbot: QtBot, tmp_path: Path, selected: tuple[int, ...], step: int, expected: str) -> None:
    names = []
    for number in range(5):
        names.append(tmp_path / f"{number}.mp4")
        names[-1].write_bytes(b"")
    window = window_with_videos(qtbot, names)
    for row in selected:
        item = window.queue.topLevelItem(row)
        assert item is not None
        item.setSelected(True)
    window.move_selected(step)
    assert "".join(path.stem for path in window.queued_paths()) == expected
    assert sorted(window.queue.indexOfTopLevelItem(item) for item in window.queue.selectedItems()) == sorted(expected.index(str(row)) for row in selected)


def test_a_copy_after_discard_holds_the_saved_values(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Discard)
    def typed_name(parent: QWidget, title: str, label: str, text: str = "") -> tuple[str, bool]:
        return "Copied", True
    monkeypatch.setattr(profileeditor.QInputDialog, "getText", typed_name)
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    margin = editor.editors["margin"].widget
    assert isinstance(margin, QSpinBox)
    margin.setValue(77)
    editor.copy_button.click()
    assert load_profile("Copied").profile.values["margin"] == 5


def test_the_chosen_profile_stays_after_editing_and_follows_a_rename(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    save_profile(Profile("A"))
    save_profile(Profile("B"))
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("A")

    def browse(editor: ProfileEditor) -> int:
        editor.names.setCurrentRow(1)
        return 0

    monkeypatch.setattr(ProfileEditor, "exec", browse)
    window.edit_profiles()
    assert window.profile_box.currentText() == "A"

    def rename(parent: QWidget, title: str, label: str, text: str = "") -> tuple[str, bool]:
        return "A2", True

    def rename_a(editor: ProfileEditor) -> int:
        editor.rename_button.click()
        editor.names.setCurrentRow(0)
        return 0

    monkeypatch.setattr(profileeditor.QInputDialog, "getText", rename)
    monkeypatch.setattr(ProfileEditor, "exec", rename_a)
    window.edit_profiles()
    assert window.profile_box.currentText() == "A2"


def test_no_preview_opens_after_the_editor_closed(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    save_profile(fast_profile())
    editor = ProfileEditor("fast", Settings())
    qtbot.addWidget(editor)
    editor.show()
    editor.preview(test_videos.plain)
    run = editor._preview
    assert run is not None
    assert run.wait(10)  # the sheet is made; its result waits in Qt's queue until events are handled
    editor.close()
    qtbot.waitUntil(lambda: editor._preview is None, timeout=10000)
    assert editor.last_preview is None


def test_the_chosen_profile_is_not_confused_with_a_later_one_of_the_same_name(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    save_profile(Profile("A"))
    save_profile(Profile("Z"))
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("A")
    names = iter(["B", "A", "C"])

    def typed_name(parent: QWidget, title: str, label: str, text: str = "") -> tuple[str, bool]:
        return next(names), True

    def rename_recreate_rename(editor: ProfileEditor) -> int:
        editor.rename_button.click()  # A becomes B
        editor.new_button.click()  # a new, unrelated A
        editor.rename_button.click()  # the new A becomes C
        return 0

    monkeypatch.setattr(profileeditor.QInputDialog, "getText", typed_name)
    monkeypatch.setattr(ProfileEditor, "exec", rename_recreate_rename)
    window.edit_profiles()
    assert window.profile_box.currentText() == "B"


def test_a_deleted_chosen_profile_gives_the_first_one(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    for name in ("A", "M", "Z"):
        save_profile(Profile(name))
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("M")

    def delete_m(editor: ProfileEditor) -> int:
        editor.delete_button.click()
        return 0

    monkeypatch.setattr(ProfileEditor, "exec", delete_m)
    window.edit_profiles()
    assert window.profile_box.currentText() == "A"


# --- dropping files and folders ---------------------------------------------------------------------------------------------------


def dragged(paths: list[Path]) -> QMimeData:
    """What a file manager hands over when files and folders are dragged."""
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
    return mime


def over_the_list(window: MainWindow) -> QPointF:
    """A point over the list, in the window's coordinates; the window is shown so Qt routes the drag as for a real one."""
    window.show()
    point = window.queue.mapTo(window, window.queue.rect().center())
    return QPointF(point)


def send(window: MainWindow, event: QEvent) -> None:
    """Through the window system's entry, so Qt itself finds the widget that takes drops."""
    handle = window.windowHandle()
    assert handle is not None
    QApplication.sendEvent(handle, event)


def drag_enter(window: MainWindow, mime: QMimeData) -> QDragEnterEvent:
    event = QDragEnterEvent(over_the_list(window), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    send(window, event)
    return event


def drag_leave(window: MainWindow) -> None:
    send(window, QDragLeaveEvent())


def drop(window: MainWindow, mime: QMimeData) -> QDropEvent:
    drag_enter(window, mime)  # Qt delivers a drop only to the widget that took the drag
    event = QDropEvent(over_the_list(window), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    send(window, event)
    return event


def lengths_read(qtbot: QtBot, window: MainWindow) -> None:
    """Waits until every add has read its lengths, so no background reading outlives the test."""
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def drop_folder(tmp_path: Path, test_videos: VideoSamples) -> Path:
    """drop/a.mp4, drop/notes.txt and drop/deeper/b.mp4; in a folder of its own, because the settings live in tmp_path too."""
    folder = tmp_path / "drop"
    (folder / "deeper").mkdir(parents=True)
    (folder / "a.mp4").write_bytes(test_videos.plain.read_bytes())
    (folder / "deeper" / "b.mp4").write_bytes(test_videos.plain.read_bytes())
    (folder / "notes.txt").write_text("not a video")
    return folder


@pytest.mark.parametrize(("subfolders", "expected"), [(False, ["a.mp4"]), (True, ["a.mp4", "b.mp4"])])
def test_a_dropped_folder_follows_include_subfolders(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, subfolders: bool, expected: list[str]) -> None:
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [])
    window.subfolders_box.setChecked(subfolders)
    mime = dragged([folder])
    assert drag_enter(window, mime).isAccepted()
    assert drop(window, mime).isAccepted()
    assert [path.name for path in window.queued_paths()] == expected
    assert window.settings.last_folder == str(folder)
    lengths_read(qtbot, window)


def test_dropped_files_add_the_videos_and_name_the_skipped_files(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [])
    drop(window, dragged([folder / "notes.txt", folder / "a.mp4"]))
    assert [path.name for path in window.queued_paths()] == ["a.mp4"]
    assert window.message.text() == "notes.txt: not a video"
    assert window.settings.last_folder == str(folder)
    drop(window, dragged([tmp_path / "gone" / "missing.mp4"]))
    assert window.settings.last_folder == str(folder)  # a file that does not exist sets no folder
    lengths_read(qtbot, window)


def test_a_dropped_video_already_in_the_queue_is_not_added_again(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [folder / "a.mp4"])
    window.subfolders_box.setChecked(True)
    drop(window, dragged([folder / "a.mp4", folder]))
    assert [path.name for path in window.queued_paths()] == ["a.mp4", "b.mp4"]
    lengths_read(qtbot, window)


def test_a_drop_during_a_run_is_not_taken(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = drop_folder(tmp_path, test_videos)
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)  # a failure closes the window during the run: its question is answered
    release = threading.Event()

    def held_sheet(video: Path, profile: Profile, cancelled: threading.Event, progress: object = None) -> SheetResult:
        release.wait(5)
        raise Cancelled

    monkeypatch.setattr(mainwindow, "make_sheet", held_sheet)
    window = window_with_videos(qtbot, [test_videos.plain])
    window.start_button.click()
    mime = dragged([folder])
    try:
        assert window.running()
        assert not drag_enter(window, mime).isAccepted()
        assert window.queue.styleSheet() == ""
        assert not drop(window, mime).isAccepted()
        assert [path.name for path in window.queued_paths()] == ["plain.mp4"]
    finally:
        release.set()
    qtbot.waitUntil(lambda: not window.running(), timeout=5000)
    assert drop(window, mime).isAccepted()  # after the run the same drop is taken
    assert "a.mp4" in [path.name for path in window.queued_paths()]
    lengths_read(qtbot, window)


def test_the_drop_mark_shows_while_dragging_and_goes_away(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [])
    mime = dragged([folder])
    drag_enter(window, mime)
    assert window.queue.styleSheet() == mainwindow.DROP_MARK
    drag_leave(window)
    assert window.queue.styleSheet() == ""
    drag_enter(window, mime)
    drop(window, mime)
    assert window.queue.styleSheet() == ""
    assert not drag_enter(window, QMimeData()).isAccepted()
    assert window.queue.styleSheet() == ""
    no_path = QMimeData()
    no_path.setUrls([QUrl("file://")])  # a file link without a path is no folder: the current folder is never scanned
    assert not drag_enter(window, no_path).isAccepted()
    assert window.queue.styleSheet() == ""
    lengths_read(qtbot, window)
