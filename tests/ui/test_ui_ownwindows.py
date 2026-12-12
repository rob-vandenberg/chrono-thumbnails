"""Every window the program opens is its own and follows the program's colours, each option window keeps its changes with OK and
throws them away with Cancel, no window but the main one carries the program's name, and every window opens where it was left
(decisions D-015, D-017)."""
import threading
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QTimer
from PySide6.QtWidgets import QApplication, QColorDialog, QComboBox, QDialog, QFileDialog, QFontDialog, QInputDialog, QPushButton, QWidget
from PySide6.QtWidgets import QCheckBox, QGridLayout
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import BY_KEY
import json

from chrono_thumbnails.config.profile import Profile, file_of, load_profile, save_profile
from chrono_thumbnails.config.settings import Settings
from chrono_thumbnails.core.videonames import KNOWN_EXTENSIONS
from chrono_thumbnails.ui import mainwindow, ownwindows
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.ui.optionwindows import ColourButton, ExtensionsWindow
from chrono_thumbnails.ui.ownwindows import DropsDown, ask_lines, ask_open_file, ask_text
from chrono_thumbnails.ui.settingswindow import SettingsWindow
from tests.conftest import VideoSamples

# --- Version ------------------------------------------------------------
__version__ = "test_ui_ownwindows.py 3.1.146"

# --- Version history ----------------------------------------------------
# v3.1.146: The Settings window's title names the program (D-037)
# v3.0.134: A list opens under its box in a window with room for it there; it stays inside its window (the owner)
# v3.0.133: Tests run in Dutch too: the Include subfolders box is found by its place; a test of the US English words is marked english_words (D-034)
# v3.0.130: Every file window and Add URL is given the key of its place (D-034)
# v2.0.125: A file window shows only the name of a file type
# v2.0.104: A file window can be made narrower than its list of file types
# v2.0.100: The tests of the smaller option windows and the Profiles, Environment and Settings windows go with them; those that
#           still hold check the one Settings window (D-029)
# v1.0.75: Initial: the program's own windows, their buttons, their titles and their places (D-015, D-017)


def catch(monkeypatch: pytest.MonkeyPatch, window_class: type[QDialog]) -> list[QDialog]:
    """Keeps every window of this kind the program opens, and answers it with Cancel so nothing stands waiting."""
    seen: list[QDialog] = []

    def instead(dialog: QDialog) -> int:
        seen.append(dialog)
        return int(QDialog.DialogCode.Rejected.value)

    monkeypatch.setattr(window_class, "exec", instead)
    return seen


@pytest.mark.english_words
def test_the_colour_window_is_the_programs_own_and_hangs_from_the_window(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: the desktop's own colour window never follows the program's colours, and a button's colour may not reach it
    window = QWidget()
    qtbot.addWidget(window)
    button = ColourButton(lambda colour: None)
    button.setParent(window)
    button.set_colour("#ff0000")
    seen = catch(monkeypatch, QColorDialog)
    button.choose()
    assert len(seen) == 1
    asked = seen[0]
    assert isinstance(asked, QColorDialog)
    assert asked.testOption(QColorDialog.ColorDialogOption.DontUseNativeDialog)  # the program draws it, so it follows dark
    assert asked.parent() is window  # not the button, whose style sheet would otherwise paint the whole window red
    assert asked.styleSheet() == "" and asked.windowTitle() == "Colour"


def test_a_colour_button_paints_itself_alone(qtbot: QtBot) -> None:
    # D-017: a style sheet without a name reaches every widget below it as well
    button = ColourButton(lambda colour: None)
    qtbot.addWidget(button)
    button.set_colour("#00ff00")
    assert button.styleSheet().startswith("QPushButton {")  # only buttons, so nothing below it is painted green


@pytest.mark.english_words
def test_the_font_and_file_windows_are_the_programs_own(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: every window the program opens is drawn by the program, not by the desktop, and hangs from the window
    window = QWidget()
    qtbot.addWidget(window)
    inside = QPushButton(window)  # opened from a widget inside the window, as the program does
    fonts = catch(monkeypatch, QFontDialog)
    ownwindows.own_font_window(window.font(), inside).exec()
    assert len(fonts) == 1 and isinstance(fonts[0], QFontDialog)
    assert fonts[0].testOption(QFontDialog.FontDialogOption.DontUseNativeDialog)
    assert fonts[0].windowTitle() == "Choose font" and fonts[0].parent() is window
    files = catch(monkeypatch, QFileDialog)
    ask_open_file(inside, "Choose", "", "All files (*)", "one")
    ownwindows.ask_open_files(inside, "Choose", "", "All files (*)", "several")
    ownwindows.ask_folder(inside, "Choose", "", "folder")
    ownwindows.ask_save_file(inside, "Save", "name.json", "Profiles (*.json)", "saving", "json")
    assert len(files) == 4 and all(isinstance(asked, QFileDialog) for asked in files)
    for asked in files:
        assert isinstance(asked, QFileDialog)
        assert asked.testOption(QFileDialog.Option.DontUseNativeDialog)  # the program draws it, so it follows dark
        assert asked.parent() is window  # the window, never the button it was opened from
    one, several, folder, saving = files
    assert isinstance(one, QFileDialog) and isinstance(several, QFileDialog) and isinstance(folder, QFileDialog)
    assert isinstance(saving, QFileDialog)
    assert one.fileMode() == QFileDialog.FileMode.ExistingFile  # one file that is there
    assert several.fileMode() == QFileDialog.FileMode.ExistingFiles  # as many as the person picks
    assert folder.fileMode() == QFileDialog.FileMode.Directory and folder.testOption(QFileDialog.Option.ShowDirsOnly)
    assert saving.acceptMode() == QFileDialog.AcceptMode.AcceptSave  # a window that writes, not one that opens
    assert saving.selectedFiles() and Path(saving.selectedFiles()[0]).name == "name.json"  # the name it was given
    assert saving.defaultSuffix() == "json"  # a name without an extension still becomes a profile file
    assert not saving.testOption(QFileDialog.Option.DontConfirmOverwrite)  # writing over a file is asked about


def test_the_windows_that_ask_for_text_are_half_again_as_wide(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: a profile name or a web address must fit, so these windows open wider than they need
    window = QWidget()
    qtbot.addWidget(window)
    inside = QPushButton(window)
    asked = catch(monkeypatch, QInputDialog)
    ask_text(inside, "New profile", "Profile name:", "Default")
    ask_lines(inside, "Add URL", "Web addresses of videos, one per line:", "add_url")
    assert len(asked) == 2 and all(one.parent() is window for one in asked)
    one_line, several_lines = asked
    assert isinstance(one_line, QInputDialog) and isinstance(several_lines, QInputDialog)
    assert one_line.windowTitle() == "New profile" and one_line.labelText() == "Profile name:"
    assert one_line.textValue() == "Default"  # the name it opened with stands there, ready to be changed
    assert not one_line.testOption(QInputDialog.InputDialogOption.UsePlainTextEditForTextInput)
    assert several_lines.testOption(QInputDialog.InputDialogOption.UsePlainTextEditForTextInput)  # a list of addresses
    assert several_lines.windowTitle() == "Add URL" and several_lines.labelText() == "Web addresses of videos, one per line:"
    for dialog in asked:
        wanted = dialog.sizeHint().width()
        assert int(wanted * 1.45) <= dialog.width() <= int(wanted * 1.55) + 2  # half again as wide, give or take the rounding


def test_a_drop_down_opens_under_its_box(qtbot: QtBot) -> None:
    # D-017: a list opens under its box whenever there is room there, however near the bottom of a group the box stands; since
    # 3.0.134 the room is that of its window (the owner)
    window = QWidget()
    qtbot.addWidget(window)
    box = DropsDown(window)
    box.addItems([f"choice {number}" for number in range(6)])
    window.resize(200, 400)
    window.show()
    qtbot.waitExposed(window)
    box.move(10, 50)
    box.showPopup()
    view = box.view().window()
    under = box.mapToGlobal(QPoint(0, box.height()))
    screen = box.screen().availableGeometry()
    try:
        assert under.y() + view.height() <= screen.bottom()  # the screen has room, so the list must stand below
        assert view.y() == under.y()  # under the box, not over it and not above it
    finally:
        box.hidePopup()


def test_a_drop_down_with_no_room_below_keeps_qts_own_place(qtbot: QtBot) -> None:
    # D-017: the edge of the screen is the one thing that may send the list upwards
    window = QWidget()
    qtbot.addWidget(window)
    box = DropsDown(window)
    box.addItems([f"choice {number}" for number in range(6)])
    window.show()
    qtbot.waitExposed(window)
    screen = box.screen().availableGeometry()
    window.move(screen.left(), max(screen.top(), screen.bottom() - box.sizeHint().height() - 4))  # at the very bottom
    box.showPopup()
    view = box.view().window()
    try:
        assert view.y() < box.mapToGlobal(QPoint(0, box.height())).y()  # it went up, because there is no room below
    finally:
        box.hidePopup()


def test_closing_stops_the_readers_of_the_lengths_and_waits_for_them(qtbot: QtBot, test_videos: VideoSamples,
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    # P13: a reader still running when the window is gone printed a RuntimeError in the terminal
    reading = threading.Event()
    stopped = threading.Event()

    def slow_probe(path: object, cancelled: threading.Event | None = None) -> object:
        reading.set()
        while cancelled is not None and not cancelled.is_set():  # it ends when the closing stops it, not by itself
            threading.Event().wait(0.02)
        stopped.set()
        return probe_video(Path(str(path)), cancelled)

    monkeypatch.setattr(mainwindow, "probe_video", slow_probe)
    window = MainWindow()
    qtbot.addWidget(window)
    window.add_videos([Path(str(test_videos.plain))], [])
    runs = list(window._length_runs)
    assert runs and reading.wait(10)  # a reader is really busy and will not end on its own
    window.close()
    assert stopped.is_set()  # the closing stopped it
    assert all(run.wait(0) for run in runs)  # and waited until it was really over (P13)


def test_what_is_typed_in_a_text_window_comes_back(qtbot: QtBot) -> None:
    # D-017: the window gives back what the person typed in it, not what it opened with
    window = QWidget()
    qtbot.addWidget(window)

    trouble: list[str] = []

    def end_whatever_stands() -> None:
        standing = QApplication.activeModalWidget()
        if standing is not None:  # a last resort: no test may stand waiting for a window (AGENTS 4.3.4)
            trouble.append(f"the window was still standing: {standing.windowTitle()}")
            standing.close()

    def type_in_it(text: str) -> None:
        def fill() -> None:
            standing = QApplication.activeModalWidget()
            if isinstance(standing, QInputDialog):  # never an assert in here: it would leave the window standing (AGENTS 4.3.4)
                standing.setTextValue(text)
                standing.accept()
                return
            trouble.append(f"no window to type in: {standing}")
            if standing is not None:
                standing.close()

        QTimer.singleShot(0, fill)
        QTimer.singleShot(2000, end_whatever_stands)

    type_in_it("Holiday")
    name, accepted = ask_text(window, "New profile", "Profile name:", "Default")
    assert (name, accepted) == ("Holiday", True)  # what was typed, not the name it opened with
    type_in_it("https://example.com/clip.mp4")
    lines, accepted = ask_lines(window, "Add URL", "Web addresses:", "add_url")
    assert (lines, accepted) == ("https://example.com/clip.mp4", True)

    def leave_it() -> None:
        standing = QApplication.activeModalWidget()
        if not isinstance(standing, QDialog):
            trouble.append("no window to leave")
            return
        standing.reject()

    QTimer.singleShot(0, leave_it)
    QTimer.singleShot(2000, end_whatever_stands)
    name, accepted = ask_text(window, "New profile", "Profile name:", "Default")
    assert not accepted and not trouble  # the window was left without a name


def subfolder_boxes(dialog: QFileDialog) -> list[QCheckBox]:
    """The Include subfolders tick box, found by its place as the program puts it, in a row of its own under Qt's grid, so it is
    found the same in every language (D-034)."""
    layout = dialog.layout()
    if not isinstance(layout, QGridLayout):
        return []
    item = layout.itemAtPosition(layout.rowCount() - 1, 0)
    box = item.widget() if item is not None else None
    return [box] if isinstance(box, QCheckBox) else []


def test_the_add_folders_window_asks_about_the_subfolders(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # D-018 item 16: the tick box left the main window and stands in the window where the folder is picked
    window = MainWindow()
    qtbot.addWidget(window)
    assert not any(isinstance(box, QCheckBox) and "subfolder" in box.text().lower()
                   for box in window.findChildren(QCheckBox))  # not on the home screen any more
    seen: list[QFileDialog] = []

    def instead(dialog: QFileDialog) -> int:
        seen.append(dialog)
        return int(QDialog.DialogCode.Rejected.value)

    monkeypatch.setattr(QFileDialog, "exec", instead)
    window.settings.include_subfolders = True
    window.add_folders_button.click()
    assert len(seen) == 1
    ticks = subfolder_boxes(seen[0])
    assert len(ticks) == 1 and ticks[0].isChecked()  # it stands in that window, with the answer of the last time
    assert seen[0].fileMode() == QFileDialog.FileMode.Directory
    window.settings.include_subfolders = False  # and the other way round: the box starts off when the answer was off
    window.add_folders_button.click()
    ticks = subfolder_boxes(seen[1])
    assert len(ticks) == 1 and not ticks[0].isChecked()


def test_the_answer_about_subfolders_is_kept_with_the_folder(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # D-018 item 16: what the person ticks there is remembered with the folder they pick; a window they leave changes nothing
    window = MainWindow()
    qtbot.addWidget(window)
    window.settings.include_subfolders = True
    folder = tmp_path / "videos"
    folder.mkdir()

    def untick_and_leave(dialog: QFileDialog) -> int:
        for box in subfolder_boxes(dialog):
            box.setChecked(False)
        return int(QDialog.DialogCode.Rejected.value)

    monkeypatch.setattr(QFileDialog, "exec", untick_and_leave)
    window.add_folders_button.click()
    assert window.settings.include_subfolders  # the window was left without a folder: nothing changed

    def untick_and_pick(dialog: QFileDialog) -> int:
        for box in subfolder_boxes(dialog):
            box.setChecked(False)
        dialog.selectFile(str(folder))
        return int(QDialog.DialogCode.Accepted.value)

    monkeypatch.setattr(QFileDialog, "exec", untick_and_pick)
    window.add_folders_button.click()
    assert not window.settings.include_subfolders  # picked with the box unticked: kept for the next time
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)


@pytest.mark.english_words
def test_a_field_without_words_still_has_a_name_in_a_message(qtbot: QtBot) -> None:
    # OR-4 with D-018 item 16: a value that could not be used says which field it was, also for a field that carries no words
    for key in ("cut_start_percent", "intro_rarely", "timeline_flow", "outro_every_seconds"):
        assert BY_KEY[key].name  # it is named in "… had an unusable value; it is back at its default"
    assert BY_KEY["cut_start_percent"].name == "Skip the first, %" and BY_KEY["sheet_max_height"].name == "Largest sheet height"
    assert all(spec.name for spec in BY_KEY.values())  # every field is named in such a message
    names = [spec.name for spec in BY_KEY.values()]
    assert len(names) == len(set(names))  # and no two of them answer to the same name
    save_profile(Profile("A"))  # the folder exists once a profile was written there
    kept = {key: value for key, value in Profile("A").values.items()}
    kept["cut_start_percent"] = "not a number"
    file_of("A").write_text(json.dumps({"name": "A", "values": kept}), encoding="utf-8")
    loaded = load_profile("A")
    assert any("Skip the first, %" in line for line in loaded.problems)  # the message says which field it was


def test_the_answer_about_subfolders_is_written_at_once(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # D-018 item 16: a program that is killed later still knows what the person ticked there
    window = MainWindow()
    qtbot.addWidget(window)
    window.settings.include_subfolders = True
    folder = tmp_path / "videos"
    folder.mkdir()
    written: list[bool] = []

    def instead(settings: Settings) -> None:
        written.append(settings.include_subfolders)

    monkeypatch.setattr(mainwindow, "save_settings", instead)

    def untick_and_pick(dialog: QFileDialog) -> int:
        for box in subfolder_boxes(dialog):
            box.setChecked(False)
        dialog.selectFile(str(folder))
        return int(QDialog.DialogCode.Accepted.value)

    monkeypatch.setattr(QFileDialog, "exec", untick_and_pick)
    window.add_folders_button.click()
    assert written == [False]  # written as soon as the folder was picked
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)



@pytest.mark.english_words
def test_no_window_but_the_main_one_and_settings_carries_the_programs_name(qtbot: QtBot) -> None:
    # D-017: the program's name and version stand in the main window's title; the Settings window is titled "<Program name> -
    # Settings", without the version (APPLICATION-REQUIREMENTS 1.1, D-037)
    main = MainWindow()
    qtbot.addWidget(main)
    assert "Chrono Thumbnails" in main.windowTitle()
    assert "Chrono Thumbnails" not in QApplication.applicationDisplayName()  # Qt adds no name of ours to every other window
    save_profile(Profile("A"))
    window = SettingsWindow("A", Settings(), main)
    qtbot.addWidget(window)
    assert window.windowTitle() == "Chrono Thumbnails - Settings"


def test_the_drop_downs_of_the_program_are_the_ones_that_drop_down(qtbot: QtBot) -> None:
    # D-017: the rule holds for every list of the program, not only for one built in a test
    main = MainWindow()
    qtbot.addWidget(main)
    assert isinstance(main.profile_box, DropsDown)
    save_profile(Profile("A"))
    window = SettingsWindow("A", Settings())
    qtbot.addWidget(window)
    lists = window.findChildren(QComboBox)
    assert len(lists) > 5 and all(isinstance(one, DropsDown) for one in lists)


def test_the_choose_font_button_opens_the_programs_own_window(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: through the button, not only when the helper is called by hand
    save_profile(Profile("A"))
    window = SettingsWindow("A", Settings())
    qtbot.addWidget(window)
    fonts = catch(monkeypatch, QFontDialog)
    button = [one for one in window.editors["header_font"].widget.findChildren(QPushButton)][0]
    button.click()
    assert len(fonts) == 1 and isinstance(fonts[0], QFontDialog)
    assert fonts[0].testOption(QFontDialog.FontDialogOption.DontUseNativeDialog)
    assert fonts[0].parent() is window  # the window, never the button or the line it stands on


def test_the_video_extensions_window_hangs_from_its_window(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: a window opened from a button hangs from the window that button stands in
    save_profile(Profile("A"))
    window = SettingsWindow("A", Settings())
    qtbot.addWidget(window)
    window.sidebar.setCurrentItem(window.items["Program"])
    opened = catch(monkeypatch, ExtensionsWindow)
    button = window.editors["video_extensions"].widget
    assert isinstance(button, QPushButton)
    button.click()
    assert len(opened) == 1 and opened[0].parent() is window  # the window, never the button


def test_a_file_window_can_be_made_narrower_than_its_list_of_file_types(qtbot: QtBot) -> None:
    # 2.0.104, the owner: the "Files of type" text of all video extensions made the window as wide as that text
    patterns = " ".join(f"*.{extension}" for extension in sorted(KNOWN_EXTENSIONS))
    short = ownwindows._file_window(None, "Preview a video", "", "Videos (*.mp4);;All files (*)", "preview_video")
    long = ownwindows._file_window(None, "Preview a video", "", f"Videos ({patterns});;All files (*)", "preview_video")
    for dialog in (short, long):
        qtbot.addWidget(dialog)
    room = long.fontMetrics().horizontalAdvance("x" * ownwindows.FILE_TYPE_CHARACTERS)
    assert long.sizeHint().width() <= short.sizeHint().width() + room
    assert long.minimumSizeHint().width() <= short.minimumSizeHint().width() + room


def test_a_file_window_shows_only_the_name_of_a_file_type(qtbot: QtBot) -> None:
    # 2.0.125, the owner: "Files of type" listed every video pattern on one long line
    patterns = " ".join(f"*.{extension}" for extension in sorted(KNOWN_EXTENSIONS))
    dialog = ownwindows._file_window(None, "Add videos", "", f"Videos ({patterns});;All files (*)", "add_videos")
    qtbot.addWidget(dialog)
    types = dialog.findChild(QComboBox, "fileTypeCombo")
    assert types is not None
    assert [types.itemText(index) for index in range(types.count())] == ["Videos", "All files"]
    assert dialog.selectedNameFilter() == f"Videos ({patterns})"  # the window still shows only the videos
