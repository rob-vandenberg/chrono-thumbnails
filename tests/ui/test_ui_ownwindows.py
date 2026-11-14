"""Every window the program opens is its own and follows the program's colours, each option window keeps its changes with OK and
throws them away with Cancel, no window but the main one carries the program's name, and every window opens where it was left
(decisions D-015, D-017)."""
import threading
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QRect, QSize, QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (QApplication, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFontDialog, QGroupBox, QInputDialog,
                               QMessageBox, QPushButton, QSpinBox, QWidget)
from PySide6.QtWidgets import QCheckBox, QRadioButton
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import BY_KEY, ENVIRONMENT, SETTINGS
import json

from chrono_thumbnails.config.profile import Profile, file_of, load_profile, save_profile
from chrono_thumbnails.config.settings import Settings, load_settings
from chrono_thumbnails.ui import mainwindow, optionwindows, ownwindows, profileeditor
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.ui.optionwindows import ColourButton, ExtensionsWindow, SettingsWindow
from chrono_thumbnails.ui.ownwindows import DropsDown, ask_colour, ask_lines, ask_open_file, ask_text
from tests.conftest import VideoSamples
from tests.ui.test_ui_windows import Answers

# --- Version ------------------------------------------------------------
__version__ = "test_ui_ownwindows.py 1.0.75"

# --- Version history ----------------------------------------------------
# v1.0.75: Initial: the program's own windows, their buttons, their titles and their places (D-015, D-017)


def catch(monkeypatch: pytest.MonkeyPatch, window_class: type[QDialog]) -> list[QDialog]:
    """Keeps every window of this kind the program opens, and answers it with Cancel so nothing stands waiting."""
    seen: list[QDialog] = []

    def instead(dialog: QDialog) -> int:
        seen.append(dialog)
        return int(QDialog.DialogCode.Rejected.value)

    monkeypatch.setattr(window_class, "exec", instead)
    return seen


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
    ask_open_file(inside, "Choose", "", "All files (*)")
    ownwindows.ask_open_files(inside, "Choose", "", "All files (*)")
    ownwindows.ask_folder(inside, "Choose", "")
    ownwindows.ask_save_file(inside, "Save", "name.json", "Profiles (*.json)", "json")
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
    ask_lines(inside, "Add URL", "Web addresses of videos, one per line:")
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
    # D-017: only the edge of the screen may send a list upwards, never the edge of a window or of a group
    window = QWidget()
    qtbot.addWidget(window)
    box = DropsDown(window)
    box.addItems([f"choice {number}" for number in range(6)])
    window.resize(200, 80)
    window.show()
    qtbot.waitExposed(window)
    box.move(10, 50)  # near the bottom of its window, where Qt would send the list upwards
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


def test_no_window_but_the_main_one_carries_the_programs_name(qtbot: QtBot) -> None:
    # D-017: the program's name and version stand in the main window's title alone
    mainwindow_ = MainWindow()
    qtbot.addWidget(mainwindow_)
    assert "Chrono Thumbnails" in mainwindow_.windowTitle()
    assert "Chrono Thumbnails" not in QApplication.applicationDisplayName()  # Qt adds no name of ours to every other window
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    assert editor.windowTitle() == "Profiles"
    for title, window in editor.windows.items():
        assert window.windowTitle() == title and "Chrono" not in window.windowTitle()


def test_an_option_window_keeps_its_place(qtbot: QtBot) -> None:
    # D-017: a window opens where it was left
    settings = Settings()
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    window = editor.windows["Effects"]
    editor.open_window("Effects")
    qtbot.waitExposed(window)
    window.move(QPoint(140, 160))
    window.resize(QSize(620, 480))
    window.reject()
    assert settings.window_places.get("Effects")
    again = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(again)
    again.open_window("Effects")
    qtbot.waitExposed(again.windows["Effects"])
    assert again.windows["Effects"].size() == QSize(620, 480)


def test_cancel_in_a_smaller_window_puts_its_fields_back(qtbot: QtBot) -> None:
    # D-015: OK keeps what was changed there; Cancel puts back the values that window opened with
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    started = editor.current("white_border_px")
    editor.open_window("Effects")
    editor.field_changed("white_border_px", int(started) + 7)
    assert editor.current("white_border_px") == int(started) + 7
    editor.windows["Effects"].reject()  # Cancel
    assert editor.current("white_border_px") == started
    editor.open_window("Effects")
    editor.field_changed("white_border_px", int(started) + 7)
    editor.windows["Effects"].accept()  # OK
    assert editor.current("white_border_px") == int(started) + 7


def test_cancel_in_the_profiles_window_writes_nothing_at_all(qtbot: QtBot) -> None:
    # D-015, the owner's words: OK there in a smaller window and then Cancel here means nothing is saved
    save_profile(Profile("A"))
    before = load_profile("A").profile.whole("white_border_px")
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    editor.field_changed("white_border_px", before + 9)
    editor.windows["Effects"].accept()  # OK in the smaller window: kept in the profile in hand, written nowhere
    editor.leave_without_saving()  # Cancel in the Profiles window
    assert load_profile("A").profile.whole("white_border_px") == before  # the file never changed


def test_ok_in_the_profiles_window_keeps_the_profile_and_closes(qtbot: QtBot) -> None:
    save_profile(Profile("A"))
    before = load_profile("A").profile.whole("white_border_px")
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    editor.field_changed("white_border_px", before + 4)
    editor.keep_and_close()
    assert load_profile("A").profile.whole("white_border_px") == before + 4
    assert not editor.isVisible()


def test_the_background_group_has_a_window_and_a_button_of_its_own(qtbot: QtBot) -> None:
    # D-015: Background left the middle column of the Profiles window
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    assert "Background" in editor.windows and "Background" in editor.window_buttons
    assert editor.window_buttons["Background"].text() == "Background"
    titles = [box.title() for box in editor.options.findChildren(QGroupBox)]
    assert "Background" not in titles  # not in the column any more
    assert any(BY_KEY[key].group == "Background" for key in editor.window_keys["Background"])


def test_an_option_window_has_ok_and_cancel_and_no_note(qtbot: QtBot) -> None:
    # D-015: the line "Close the form to keep changes" is gone, and the first group starts at the top
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    for window in editor.windows.values():
        texts = [button.text().replace("&", "") for button in window.buttons.buttons()]
        assert "OK" in texts and "Cancel" in texts
        assert all("Close the form" not in str(getattr(child, "text", lambda: "")()) for child in window.findChildren(QWidget))
        layout = window.layout()
        assert layout is not None
        first = layout.itemAt(0)
        assert first is not None and first.widget() is window.content  # nothing above the groups


def test_the_settings_windows_put_everything_back_on_cancel(qtbot: QtBot) -> None:
    # D-017: Settings and Environment save each change at once, so Cancel must write the old values back
    settings = Settings()
    parent = QWidget()
    qtbot.addWidget(parent)
    for window_name, key in ((SETTINGS, "own_folder_on"), (ENVIRONMENT, "jpeg_quality")):
        window = SettingsWindow(settings, parent, window_name)  # its parent owns it, so the test lets go of it with that parent
        before = settings.program.values[key]
        window.changed(key, (not before) if isinstance(before, bool) else int(before) - 1)
        assert settings.program.values[key] != before
        window.reject()  # Cancel
        assert settings.program.values[key] == before


def test_load_defaults_is_a_button_of_normal_size(qtbot: QtBot) -> None:
    # D-017: it stood stretched across the whole window
    settings = Settings()
    parent = QWidget()
    qtbot.addWidget(parent)
    window = SettingsWindow(settings, parent, ENVIRONMENT)
    window.show()
    qtbot.waitExposed(window)
    button = window.defaults_button
    assert button.width() < window.width() // 2
    assert button.width() <= int(button.sizeHint().width() * 1.5) + 2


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


def test_a_smaller_window_never_puts_one_profiles_values_into_another(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015: the smaller windows stay open while the person picks another profile in the list
    Answers(monkeypatch, QMessageBox.StandardButton.Discard)  # the switch asks about the unsaved change and is answered
    save_profile(Profile("A"))
    save_profile(Profile("B"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    editor.field_changed("white_border_px", 23)
    editor.switch_to("B")  # another profile, with the Effects window still standing open
    assert not editor.windows["Effects"].isVisible()  # it closed with the profile it belonged to
    born = editor.current("white_border_px")
    editor.windows["Effects"].reject()  # a late Cancel there may not reach into this profile
    assert editor.current("white_border_px") == born
    editor.keep_and_close()
    assert load_profile("B").profile.whole("white_border_px") == born


def test_ok_in_the_profiles_window_puts_back_a_smaller_window_that_was_never_answered(qtbot: QtBot) -> None:
    # D-015, the owner's rule: a change in a smaller window counts when that window's own OK is pressed
    save_profile(Profile("A"))
    before = load_profile("A").profile.whole("white_border_px")
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    editor.field_changed("white_border_px", before + 11)  # changed there, but that window is never answered
    editor.keep_and_close()  # OK in the Profiles window
    assert load_profile("A").profile.whole("white_border_px") == before


def test_pressing_the_button_again_keeps_what_the_window_opened_with(qtbot: QtBot) -> None:
    # D-015: the second press may not take the already changed values as the ones to go back to
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    before = editor.current("white_border_px")
    editor.open_window("Effects")
    editor.field_changed("white_border_px", int(before) + 5)
    editor.open_window("Effects")  # the button again, while the window still stands
    editor.windows["Effects"].reject()
    assert editor.current("white_border_px") == before


def test_the_cross_of_a_smaller_window_does_what_cancel_does(qtbot: QtBot) -> None:
    # D-015: closing with the window's own cross throws the changes of that window away
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    before = editor.current("white_border_px")
    editor.open_window("Effects")
    editor.field_changed("white_border_px", int(before) + 3)
    editor.windows["Effects"].close()  # the cross, not the Cancel button
    assert editor.current("white_border_px") == before


def test_a_window_place_is_written_at_once(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: a program that is killed later still opens its windows where they were left
    written: list[Settings] = []

    def instead(settings: Settings) -> None:
        written.append(settings)

    monkeypatch.setattr(optionwindows, "save_settings", instead)
    settings = Settings()
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    editor.windows["Effects"].accept()
    assert written and settings.window_places.get("Effects")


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
    lines, accepted = ask_lines(window, "Add URL", "Web addresses:")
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


def test_cancel_in_a_smaller_window_leaves_the_profile_as_unchanged_as_it_was(qtbot: QtBot) -> None:
    # D-015: a change that was put back may not leave the profile marked as changed
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    assert not editor.dirty
    editor.open_window("Effects")
    editor.field_changed("white_border_px", int(editor.current("white_border_px")) + 2)
    assert editor.dirty
    editor.windows["Effects"].reject()
    assert not editor.dirty  # nothing differs from the saved profile, so nothing is asked later


def test_the_drop_downs_of_the_program_are_the_ones_that_drop_down(qtbot: QtBot) -> None:
    # D-017: the rule holds for every list of the program, not only for one built in a test
    window = MainWindow()
    qtbot.addWidget(window)
    assert isinstance(window.profile_box, DropsDown)
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    lists = [editor.editors[key].widget for key in editor.editors if isinstance(editor.editors[key].widget, QComboBox)]
    assert lists and all(isinstance(one, DropsDown) for one in lists)


def test_the_settings_and_environment_windows_follow_the_same_rules(qtbot: QtBot) -> None:
    # D-017: title without the program's name, a place of its own, and a cross that does what Cancel does
    settings = Settings()
    parent = QWidget()
    qtbot.addWidget(parent)
    window = SettingsWindow(settings, parent, ENVIRONMENT)
    window.show()
    qtbot.waitExposed(window)
    assert window.windowTitle() == ENVIRONMENT and "Chrono" not in window.windowTitle()
    texts = [button.text().replace("&", "") for button in window.buttons.buttons()]
    assert "OK" in texts and "Cancel" in texts
    before = settings.program.values["jpeg_quality"]
    window.changed("jpeg_quality", int(before) - 3)
    window.close()  # the window's own cross
    assert settings.program.values["jpeg_quality"] == before  # it did what Cancel does
    assert settings.window_places.get(ENVIRONMENT)  # and it kept its place
    again = SettingsWindow(settings, parent, ENVIRONMENT)
    again.show()
    qtbot.waitExposed(again)
    assert again.size() == window.size()


def test_cancel_shows_the_old_values_again(qtbot: QtBot) -> None:
    # D-015: the fields must show what the profile holds again, not the numbers that were thrown away
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    shown = editor.editors["white_border_px"].widget
    assert isinstance(shown, QSpinBox)
    before = shown.value()
    editor.open_window("Effects")
    shown.setValue(before + 6)  # as the person types in the box
    assert editor.current("white_border_px") == before + 6
    editor.windows["Effects"].reject()
    assert shown.value() == before and editor.current("white_border_px") == before


def test_the_buttons_of_the_profiles_window_are_wired_to_what_they_say(qtbot: QtBot) -> None:
    # D-015: OK keeps and closes, Cancel writes nothing; a test that calls the methods would not see them swapped
    save_profile(Profile("A"))
    before = load_profile("A").profile.whole("white_border_px")
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    assert editor.save_button.text() == "OK" and editor.close_button.text() == "Cancel"
    editor.field_changed("white_border_px", before + 8)
    editor.close_button.click()  # Cancel
    assert load_profile("A").profile.whole("white_border_px") == before and not editor.isVisible()
    second = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(second)
    second.field_changed("white_border_px", before + 8)
    second.save_button.click()  # OK
    assert load_profile("A").profile.whole("white_border_px") == before + 8 and not second.isVisible()


def test_a_place_that_lies_off_every_screen_is_pulled_back_by_qt(qtbot: QtBot) -> None:
    # D-017: a window left on a screen that is gone opens where it can be reached; Qt itself sees to that
    settings = Settings()
    far = QWidget()
    qtbot.addWidget(far)
    far.setGeometry(QRect(30_000, 30_000, 500, 400))
    settings.window_places["Effects"] = bytes(far.saveGeometry().toBase64().data()).decode()
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    opened = editor.windows["Effects"]
    qtbot.waitExposed(opened)
    assert any(screen.availableGeometry().intersects(opened.geometry()) for screen in QApplication.screens())


def test_a_window_that_was_never_opened_keeps_no_place(qtbot: QtBot) -> None:
    # D-017: closing the Profiles window closes its smaller windows too; one that was never opened has no place worth keeping
    settings = Settings()
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.close()  # as the person closes the Profiles window without ever opening Effects
    assert settings.window_places == {}  # nothing was kept for a window nobody saw


def test_cancel_in_the_settings_window_writes_nothing_when_nothing_changed(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: a settings file that fell back to its defaults is not written over by a Cancel that changed nothing
    written: list[Settings] = []

    def instead(settings: Settings) -> None:
        written.append(settings)

    monkeypatch.setattr(optionwindows, "save_settings", instead)
    settings = Settings()
    settings.problems.append("Settings: something had an unusable value; it is back at its default")
    parent = QWidget()
    qtbot.addWidget(parent)
    window = SettingsWindow(settings, parent, SETTINGS)
    window.reject()  # Cancel, with nothing changed
    assert written == []  # the file is left exactly as it was
    assert settings.problems  # and what it said about the file is not thrown away


def test_a_settings_file_with_problems_is_never_written_for_a_window_place(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: a file this program could not read in full is not written over because a window was moved
    written: list[Settings] = []

    def instead(settings: Settings) -> None:
        written.append(settings)

    monkeypatch.setattr(optionwindows, "save_settings", instead)
    settings = Settings()
    settings.problems.append("Settings: something had an unusable value; it is back at its default")
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    qtbot.waitExposed(editor.windows["Effects"])
    editor.windows["Effects"].accept()
    assert settings.window_places.get("Effects")  # the place is known for this run
    assert written == []  # but the file is left alone


def test_the_place_is_kept_when_another_profile_is_picked(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: the smaller windows close when the profile changes; where they stood is not lost by that
    Answers(monkeypatch, QMessageBox.StandardButton.Discard)
    settings = Settings()
    save_profile(Profile("A"))
    save_profile(Profile("B"))
    editor = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    qtbot.waitExposed(editor.windows["Effects"])
    editor.switch_to("B")
    assert settings.window_places.get("Effects")


def test_cancel_in_the_settings_window_writes_the_old_values_and_colours(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: Settings saves each change at once, so a Cancel must reach the file and the colours of every open window
    applied: list[str] = []

    def instead(choice: str) -> None:
        applied.append(choice)

    monkeypatch.setattr(optionwindows, "apply_colours", instead)
    settings = Settings()
    parent = QWidget()
    qtbot.addWidget(parent)
    window = SettingsWindow(settings, parent, SETTINGS)
    window.show()
    qtbot.waitExposed(window)
    before = str(settings.program.values["colour_scheme"])
    other = "dark" if before != "dark" else "light"
    window.changed("colour_scheme", other)
    assert str(load_settings().program.values["colour_scheme"]) == other  # a change is written at once
    assert applied == [other]  # and the windows take the new colours at once
    window.reject()  # Cancel
    assert str(load_settings().program.values["colour_scheme"]) == before  # the file holds the old value again
    assert applied == [other, before]  # and the windows are put back in the colours they had


def test_the_choose_font_button_opens_the_programs_own_window(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: through the button, not only when the helper is called by hand
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    fonts = catch(monkeypatch, QFontDialog)
    button = [one for one in editor.editors["header_font"].widget.findChildren(QPushButton)][0]
    button.click()
    assert len(fonts) == 1 and isinstance(fonts[0], QFontDialog)
    assert fonts[0].testOption(QFontDialog.FontDialogOption.DontUseNativeDialog)
    assert fonts[0].parent() is editor  # the window, never the button or the line it stands on


def test_the_video_extensions_window_hangs_from_its_window(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: a window opened from a button hangs from the window that button stands in
    settings = Settings()
    parent = QWidget()
    qtbot.addWidget(parent)
    window = SettingsWindow(settings, parent, ENVIRONMENT)
    window.show()
    qtbot.waitExposed(window)
    opened = catch(monkeypatch, ExtensionsWindow)
    button = [one for one in window.findChildren(QPushButton) if "Video Extensions" in one.text()][0]
    button.click()
    assert len(opened) == 1 and opened[0].parent() is window  # the window, never the button


def test_a_window_that_was_answered_puts_nothing_back_later(qtbot: QtBot) -> None:
    # D-015: once OK or Cancel was pressed there, that window has no values left to put back
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    before = int(editor.current("white_border_px"))
    editor.open_window("Effects")
    editor.field_changed("white_border_px", before + 2)
    editor.windows["Effects"].accept()  # OK there: that is what counts
    editor.field_changed("white_border_px", before + 9)  # changed again, in the Profiles window itself
    editor.windows["Effects"].reject()  # a late Cancel of a window nobody opened again
    assert editor.current("white_border_px") == before + 9  # it put nothing back


def test_a_profile_switch_really_forgets_the_other_profiles_values(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015: what a window held belongs to the profile it was opened for
    Answers(monkeypatch, QMessageBox.StandardButton.Discard)
    first = Profile("A")
    first.set("white_border_px", 4)
    save_profile(first)
    save_profile(Profile("B"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    editor.field_changed("white_border_px", 23)
    editor.switch_to("B")
    editor.windows["Effects"].reject()  # a late Cancel may not put A's 4 into B
    assert editor.current("white_border_px") == load_profile("B").profile.whole("white_border_px")


def test_a_window_that_did_not_move_touches_no_file(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: a window opened and closed again where it stood is no reason to write the settings
    saves: list[int] = []

    def instead(settings: Settings) -> None:
        saves.append(1)

    monkeypatch.setattr(optionwindows, "save_settings", instead)
    settings = Settings()
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    qtbot.waitExposed(editor.windows["Effects"])
    editor.windows["Effects"].accept()
    written = len(saves)
    editor.open_window("Effects")
    editor.windows["Effects"].reject()  # it stands where it stood
    assert len(saves) == written


def test_a_place_that_cannot_be_written_is_no_trouble(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # OR-4: where a window stood is a convenience; a full or read-only disk may never stop the person
    def refuse(settings: Settings) -> None:
        raise OSError(13, "Permission denied")

    monkeypatch.setattr(optionwindows, "save_settings", refuse)
    settings = Settings()
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.open_window("Effects")
    qtbot.waitExposed(editor.windows["Effects"])
    editor.windows["Effects"].accept()  # it must simply close
    assert not editor.windows["Effects"].isVisible()


def test_the_ok_and_cancel_buttons_of_a_smaller_window_are_wired_to_what_they_say(qtbot: QtBot) -> None:
    # D-015: a test that calls accept() and reject() would not see the two buttons swapped
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    window = editor.windows["Effects"]
    before = int(editor.current("white_border_px"))
    editor.open_window("Effects")
    editor.field_changed("white_border_px", before + 4)
    cancel = window.buttons.button(QDialogButtonBox.StandardButton.Cancel)
    assert cancel is not None
    cancel.click()
    assert editor.current("white_border_px") == before  # Cancel put it back
    editor.open_window("Effects")
    editor.field_changed("white_border_px", before + 4)
    keep = window.buttons.button(QDialogButtonBox.StandardButton.Ok)
    assert keep is not None
    keep.click()
    assert editor.current("white_border_px") == before + 4  # OK kept it


def test_a_profile_that_cannot_be_written_keeps_the_window_open(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # OR-4: a full or read-only disk may not swallow the person's work; the window stays so they can try again
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()

    def refuse(profile: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(profileeditor, "save_profile", refuse)
    editor.field_changed("white_border_px", int(editor.current("white_border_px")) + 1)
    editor.save_button.click()  # OK
    assert editor.isVisible()  # it stays open, with the change still in it
    assert any("could not be saved" in said for said in answers.shown)
    editor.dirty = False  # the test lets the window go without being asked again


def test_cancel_in_the_profiles_window_asks_nothing(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015: Cancel throws the changes away without a question, as the owner asked
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    editor.field_changed("white_border_px", int(editor.current("white_border_px")) + 1)
    editor.close_button.click()  # Cancel
    assert answers.shown == [] and not editor.isVisible()  # nothing asked, nothing written
    assert not editor.dirty  # and nothing is left standing as a change for a later question


def test_ok_can_be_used_when_nothing_was_changed(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015: OK is the way out that keeps the profile, and a profile nobody changed is not written over by it
    written: list[object] = []

    def instead(profile: object) -> None:
        written.append(profile)

    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    assert editor.save_button.isEnabled()
    monkeypatch.setattr(profileeditor, "save_profile", instead)
    editor.save_button.click()  # OK with nothing changed
    assert written == [] and not editor.isVisible()  # it closes, and the file is left exactly as it is


def test_cancel_in_the_settings_window_shows_the_old_values_again(qtbot: QtBot) -> None:
    # D-017: the fields of that window must show what was put back, not the numbers that were thrown away
    settings = Settings()
    parent = QWidget()
    qtbot.addWidget(parent)
    window = SettingsWindow(settings, parent, ENVIRONMENT)
    window.show()
    qtbot.waitExposed(window)
    shown = window.editors["jpeg_quality"].widget
    assert isinstance(shown, QSpinBox)
    before = shown.value()
    shown.setValue(before - 5)  # as the person types in the box
    assert settings.program.values["jpeg_quality"] == before - 5
    window.reject()  # Cancel
    assert shown.value() == before and settings.program.values["jpeg_quality"] == before


def test_a_change_in_the_profiles_window_survives_a_cancel_in_a_smaller_one(qtbot: QtBot) -> None:
    # D-015: a smaller window's Cancel puts back its own fields, never what was changed in the window behind it
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    margin = int(editor.current("margin"))  # a field of the Profiles window itself
    border = int(editor.current("white_border_px"))  # a field of the Effects window
    editor.open_window("Effects")
    editor.field_changed("white_border_px", border + 3)
    editor.field_changed("margin", margin + 7)  # changed in the Profiles window while Effects stands open
    editor.windows["Effects"].reject()  # Cancel there
    assert editor.current("white_border_px") == border  # that window's own change is back
    assert editor.current("margin") == margin + 7  # the other change stands
    assert editor.dirty  # and the profile still counts as changed, so nothing is lost later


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
    ticks = [box for box in seen[0].findChildren(QCheckBox) if "subfolder" in box.text().lower()]
    assert len(ticks) == 1 and ticks[0].isChecked()  # it stands in that window, with the answer of the last time
    assert seen[0].fileMode() == QFileDialog.FileMode.Directory
    window.settings.include_subfolders = False  # and the other way round: the box starts off when the answer was off
    window.add_folders_button.click()
    ticks = [box for box in seen[1].findChildren(QCheckBox) if "subfolder" in box.text().lower()]
    assert len(ticks) == 1 and not ticks[0].isChecked()


def test_the_answer_about_subfolders_is_kept_with_the_folder(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # D-018 item 16: what the person ticks there is remembered with the folder they pick; a window they leave changes nothing
    window = MainWindow()
    qtbot.addWidget(window)
    window.settings.include_subfolders = True
    folder = tmp_path / "videos"
    folder.mkdir()

    def untick_and_leave(dialog: QFileDialog) -> int:
        for box in dialog.findChildren(QCheckBox):
            if "subfolder" in box.text().lower():
                box.setChecked(False)
        return int(QDialog.DialogCode.Rejected.value)

    monkeypatch.setattr(QFileDialog, "exec", untick_and_leave)
    window.add_folders_button.click()
    assert window.settings.include_subfolders  # the window was left without a folder: nothing changed

    def untick_and_pick(dialog: QFileDialog) -> int:
        for box in dialog.findChildren(QCheckBox):
            if "subfolder" in box.text().lower():
                box.setChecked(False)
        dialog.selectFile(str(folder))
        return int(QDialog.DialogCode.Accepted.value)

    monkeypatch.setattr(QFileDialog, "exec", untick_and_pick)
    window.add_folders_button.click()
    assert not window.settings.include_subfolders  # picked with the box unticked: kept for the next time
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)


def test_the_timeline_window_stands_in_two_columns_with_one_box_per_choice(qtbot: QtBot) -> None:
    # D-018 item 16: the window the owner drew — two columns, one sentence per line, only the box that applies
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    window = editor.windows["Advanced Timeline Control"]
    editor.open_window("Advanced Timeline Control")
    qtbot.waitExposed(window)
    boxes = {box.title(): box for box in window.findChildren(QGroupBox)}
    assert set(boxes) == {"Timeline Flow", "Specific timestep", "Randomize", "Cut first", "Cut last", "Density: Intro",
                          "Density: Outro", "Frames"}

    def place(widget: QWidget) -> QRect:
        return QRect(widget.mapTo(window, QPoint(0, 0)), widget.size())

    left = [boxes[title] for title in ("Timeline Flow", "Specific timestep", "Randomize", "Cut first", "Cut last")]
    right = [boxes[title] for title in ("Density: Intro", "Density: Outro", "Frames")]
    assert all(place(one).left() < place(other).left() for one in left for other in right)  # two columns, in that order
    assert place(window.buttons).top() > place(right[-1]).bottom()  # the buttons stand under the shorter column
    assert abs(place(window.buttons).bottom() - place(left[-1]).bottom()) <= 12  # level with the bottom of Cut last
    # only the box of the chosen unit is there, with the words of its own sentence (D-018 item 16)
    for unit, in_seconds, in_percent in (("cut_start_unit", "cut_start_seconds", "cut_start_percent"),
                                          ("cut_end_unit", "cut_end_seconds", "cut_end_percent"),
                                          ("intro_unit", "intro_seconds", "intro_percent"),
                                          ("outro_unit", "outro_seconds", "outro_percent")):
        assert editor.current(unit) == "seconds"
        assert editor.editors[in_seconds].widget.isVisibleTo(window)
        assert not editor.editors[in_percent].widget.isVisibleTo(window)
        editor.field_changed(unit, "percent")
        assert editor.editors[in_percent].widget.isVisibleTo(window)
        assert not editor.editors[in_seconds].widget.isVisibleTo(window)
        editor.field_changed(unit, "seconds")
    # and one box for the density, not three
    shown = [key for key in ("intro_oftener", "intro_rarely", "intro_every_seconds") if editor.editors[key].widget.isVisibleTo(window)]
    assert shown == ["intro_rarely"]
    editor.field_changed("intro_density", "each")
    shown = [key for key in ("intro_oftener", "intro_rarely", "intro_every_seconds") if editor.editors[key].widget.isVisibleTo(window)]
    assert shown == ["intro_every_seconds"]
    # the words that close a sentence stand after the box they belong to, not before it (D-018 item 16)
    for key in ("cut_start_unit", "cut_end_unit", "intro_unit", "outro_unit", "specific_step_seconds", "randomize_percent"):
        words = editor.editors[key].label
        assert words is not None and words.text()
        assert words.mapTo(window, QPoint(0, 0)).x() > editor.editors[key].widget.mapTo(window, QPoint(0, 0)).x()
    # and the density of the outro is gated by its own answer, for each of the three
    for answer, shown_key in (("rarely", "outro_rarely"), ("oftener", "outro_oftener"), ("each", "outro_every_seconds")):
        editor.field_changed("outro_density", answer)
        shown = [key for key in ("outro_oftener", "outro_rarely", "outro_every_seconds")
                 if editor.editors[key].widget.isVisibleTo(window)]
        assert shown == [shown_key]
    # the wording the owner approved (D-018 item 16)
    assert [BY_KEY[key].label for key in ("cut_start_on", "intro_on", "replace_single_colour_frames")] == [
        "Leave the first", "Count the first", "Try another frame for a frame of one colour"]
    assert dict(BY_KEY["intro_density"].choices) == {"rarely": "rarer", "oftener": "denser", "each": "every"}
    assert BY_KEY["timeline_flow"].default == "row_by_row"
    qtbot.waitUntil(lambda: window.width() < 1000, timeout=5000)  # it takes its own width one turn after it opens


def test_cancel_in_the_timeline_window_shows_the_box_that_applies_again(qtbot: QtBot) -> None:
    # D-018 item 16: a Cancel that puts seconds back must put the seconds box back on the line as well
    save_profile(Profile("A"))
    editor = profileeditor.ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    window = editor.windows["Advanced Timeline Control"]
    editor.open_window("Advanced Timeline Control")
    assert editor.current("cut_start_unit") == "seconds"
    editor.field_changed("cut_start_unit", "percent")
    assert editor.editors["cut_start_percent"].widget.isVisibleTo(window)
    window.reject()  # Cancel
    assert editor.current("cut_start_unit") == "seconds"
    assert editor.editors["cut_start_seconds"].widget.isVisibleTo(window)  # the box that counts is the one on the line
    assert not editor.editors["cut_start_percent"].widget.isVisibleTo(window)
    chosen = [button.text() for button in editor.editors["cut_start_unit"].widget.findChildren(QRadioButton) if button.isChecked()]
    assert chosen == ["seconds"]  # and the choice itself shows what the profile holds


def test_a_field_without_words_still_has_a_name_in_a_message(qtbot: QtBot) -> None:
    # OR-4 with D-018 item 16: a value that could not be used says which field it was, also for a field that carries no words
    for key in ("cut_start_percent", "intro_rarely", "timeline_flow", "outro_every_seconds"):
        assert BY_KEY[key].name  # it is named in "… had an unusable value; it is back at its default"
    assert BY_KEY["cut_start_percent"].name == "Cut first, %"
    window = [spec for spec in BY_KEY.values() if spec.tab == "Advanced Timeline Control"]
    assert all(spec.name for spec in window)  # every field of that window is named in such a message
    names = [spec.name for spec in window]
    assert len(names) == len(set(names))  # and no two of them answer to the same name
    save_profile(Profile("A"))  # the folder exists once a profile was written there
    kept = {key: value for key, value in Profile("A").values.items()}
    kept["cut_start_percent"] = "not a number"
    file_of("A").write_text(json.dumps({"name": "A", "values": kept}), encoding="utf-8")
    loaded = load_profile("A")
    assert any("Cut first, %" in line for line in loaded.problems)  # the message says which field it was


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
        for box in dialog.findChildren(QCheckBox):
            if "subfolder" in box.text().lower():
                box.setChecked(False)
        dialog.selectFile(str(folder))
        return int(QDialog.DialogCode.Accepted.value)

    monkeypatch.setattr(QFileDialog, "exec", untick_and_pick)
    window.add_folders_button.click()
    assert written == [False]  # written as soon as the folder was picked
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)


def test_the_message_line_of_a_window_stands_with_its_buttons(qtbot: QtBot) -> None:
    # D-018 item 16: in a window of two columns the buttons moved, and the line that says something must go with them
    settings = Settings()
    settings.problems.append("Environment: something had an unusable value; it is back at its default")
    parent = QWidget()
    qtbot.addWidget(parent)
    window = SettingsWindow(settings, parent, ENVIRONMENT)
    window.show()
    qtbot.waitExposed(window)
    said = window.problem.mapTo(window, QPoint(0, 0))
    buttons = window.buttons.mapTo(window, QPoint(0, 0))
    assert window.problem.text()
    assert said.y() < buttons.y()  # just above them, wherever they stand
    assert buttons.x() + window.buttons.width() >= window.width() - 40  # and they stand at the bottom right
