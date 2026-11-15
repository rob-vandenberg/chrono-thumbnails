import json
import threading
from collections.abc import Callable
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, QRect, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QShortcut, QColor, QGuiApplication, QImage, QDragEnterEvent, QDragLeaveEvent, QDropEvent, QFont, QFontDatabase, QFontMetrics, QPalette, QScreen
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QComboBox, QApplication, QCheckBox, QDialog, QFileDialog, QFontDialog, QGroupBox, QLabel, QMessageBox, QPlainTextEdit, QProgressBar,
                               QPushButton, QRadioButton, QSpinBox, QStyle, QWidget)
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import FIELDS, PROFILE_FIELDS, PROGRAM_FIELDS
from chrono_thumbnails.config.profile import Profile, file_of, list_profiles, load_profile, save_profile
from chrono_thumbnails.core.headertext import DEFAULT_TEMPLATE, VARIABLES
from chrono_thumbnails.config.settings import ProgramSettings, Settings, load_settings, save_settings
from chrono_thumbnails.engine.jobs import Cancelled
from chrono_thumbnails.core.programversion import program_version
from chrono_thumbnails.ui import colours, mainwindow, optionwindows, profileeditor, sheetjob
from chrono_thumbnails.ui.app import name_the_application
from chrono_thumbnails.ui.bundledfonts import register_bundled_fonts
from chrono_thumbnails.ui.colours import faded, readable_on
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.runner import BackgroundRun
from chrono_thumbnails.config.fields import BY_KEY, ENVIRONMENT
from chrono_thumbnails.core.videonames import KNOWN_EXTENSIONS, chosen_extensions
from chrono_thumbnails.ui.optionwindows import ExtensionsWindow, SettingsWindow
from chrono_thumbnails.ui.profileeditor import LATER_HOVER, ProfileEditor
from chrono_thumbnails.ui.sheetjob import SheetResult
from tests.conftest import VideoSamples
from tests.ui.test_ui_sheet import fast_profile

# --- Version ------------------------------------------------------------
__version__ = "test_ui_windows.py 1.1.83"

# --- Version history ----------------------------------------------------
# v1.1.83: The window has a smallest size, so a narrow window needs a narrow screen and a kept size is lifted (D-015)
# v1.1.82: The layout number is 5 and the window fits a 600-pixel screen, so the small-screen test uses 500 (D-015)
# v1.1.80: The header text box is three lines high, which makes the profile window shorter (D-020)
# v0.0.72: A sort in use shows as a button that is on, in the selection colour (D-018 item 12)
# v0.0.70: The sort buttons, Import and Export of the list, and the keys of the reference program (D-018)
# v0.0.68: The Matrix Type is a dropdown with one section per type; the Sheet group; no Layout window (D-015)
# v0.0.61: A dropped web link and Add URL add videos by web address; another address that is no file is still named; the fakes
#          of make_sheet take the folder for web addresses (D-027, D-014)
# v0.0.60: Every place and name of a sheet works, so a Setting of a later step stands in for the later choice; the videos of
#          one run share the folder of the run; the fakes of make_sheet take the run's start (D-026)
# v0.0.57: The later choice is a file naming scheme, now that the Special matrix works; the Special Matrix window's sets (D-023)
# v0.0.56: A Simple matrix profile starts a run; the Special matrix is the later choice (D-022)
# v0.0.55: The progress bars are drawn by the style in use
# v0.0.54: On Windows the program gives Fusion the light or dark colours
# v0.0.53: Colours is the first line of the Settings group
# v0.0.52: The Colours setting
# v0.0.48: Add Files leaves files that are no video out; a dropped address that is no local file is named
# v0.0.46: The text on both progress bars is drawn plainly in the normal text colour, no white, no shadow
# v0.0.45: The text on both progress bars keeps the normal text colour
# v0.0.44: Clear All is the bottom button
# v0.0.43: The Progress bar's text is centred, so the bar keeps the list's width on Windows too
# v0.0.42: The progress bar's text is centred, so the bar fills the Size cell on Windows too
# v0.0.40: The program's display name is the main window's title, so the name shows once
# v0.0.39: The title bar shows the version
# v0.0.37: The header text box test registers Roboto Mono itself, as the program does, so it means the same alone
# v0.0.35: Another font is one this computer has; the header text box is checked by equal letter widths, as Windows does not flag Roboto Mono fixed-width
#          the small screen is 600 high: at 728 the groups of Windows fit by squeezing a little, so no scroll bar is needed there
# v0.0.32: In a narrow window the groups scroll and the button bar stays in view
# v0.0.31: In a wider window the groups widen and the button bar keeps its width at the right edge
# v0.0.30: One column of groups; Layout and Effects windows; the owner's short button names
# v0.0.29: The Options window in 2 rows of 2 columns, at its natural size; the old window size is not used again
# v0.0.28: No current-row frame during a run either
# v0.0.27: No row is selected during a run
# v0.0.25: The list follows the work: each video that starts comes into view
# v0.0.23: A dropped file that is no video, or an add without videos, gives no message
# v0.0.22: Start makes every row again and stays usable when every row is finished; "Progress" above the bar
# v0.0.21: The header text and its font are two sections; the variables are links below the text box
# v0.0.20: The header text with its legend; the default header font is Roboto Mono (D-020)
# v0.0.18: Clear All; Clear Completed is always shown, greyed out when unusable; the button bar keeps its width
# v0.0.17: As much space above "Items: N" as between it and the list
# v0.0.16: "Items: N" is inside the list's border, above the list
# v0.0.15: A row with a progress bar is as high as a row with text
# v0.0.14: Length and Size are centered, their headers too
# v0.0.13: The item list's headers, columns that fill the width while each can be resized, their saved widths (D-018)
# v0.0.12: The item list: its columns, the progress in the Size cell, ✕ per row, Clear Completed, Start skips ✔ rows (D-018)
# v0.0.6: Profiles and Settings on the left, the Settings window for the program, the Add row below the list (D-017)
# v0.0.5: The project is called Chrono Thumbnails
# v0.0.4: The windows of the reference program: smaller windows, radio buttons, Change menus, Choose font, Quick Settings, Items: N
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


_question_watch = [0]  # which test is watching for a question; a watch of a test that is over never answers anything again


def stop_watching_questions() -> None:
    """The test is over: a watch it left behind stops, so it can never answer the question of a later test."""
    _question_watch[0] += 1


def when_the_question_stands(what: Callable[[QMessageBox], None], tries: int = 300, watch: int | None = None) -> None:
    """Does `what` with the Stop question as soon as it stands on screen: the question has its own event loop, so it may take a
    turn of the loop before it is there. The watch belongs to the test that started it and dies with it."""
    mine = _question_watch[0] if watch is None else watch

    def look() -> None:
        if _question_watch[0] != mine:
            return  # the test that asked to watch is over
        box = QApplication.activeModalWidget()
        if isinstance(box, QMessageBox):
            try:
                what(box)
            finally:  # whatever goes wrong in the check, the question is answered: a test must fail, never stand waiting
                if box.isVisible():  # a close() is ignored by a question without an escape button, a button press never is
                    for button in box.buttons():
                        if button.text().replace("&", "") == "Yes, abort":
                            button.click()
                            break
                    else:
                        box.close()
        elif tries > 1:
            when_the_question_stands(what, tries - 1, mine)
        else:  # no question came: anything that is standing is closed, so the test fails instead of waiting for ever. Nothing is
            standing = QApplication.activeModalWidget()  # raised here: a word raised in a timer lands on whatever test is running
            if standing is not None:  # then, and every test that uses this helper says itself what it expected to be asked
                standing.close()

    QTimer.singleShot(10, look)


def answer_the_question(box: QMessageBox, wanted: str) -> None:
    """Presses the button with this text, as the person does."""
    for button in box.buttons():
        if button.text().replace("&", "") == wanted:
            button.click()
            return
    raise AssertionError(f"the question has no button {wanted}")


def press_stop(window: MainWindow, abort: bool) -> str:
    """Presses Stop and answers its question as the person would; gives the question that was asked (D-018 item 15)."""
    asked: list[str] = []

    def answer(box: QMessageBox) -> None:
        asked.append(box.text())
        answer_the_question(box, "Yes, abort" if abort else "Continue processing")

    when_the_question_stands(answer)  # the question waits for an answer, so it is answered from inside its own window
    window.stop_button.click()
    assert asked, "Stop asked nothing"
    return asked[0]


def end_the_run(window: QWidget) -> None:
    """Ends a run before the test's window is closed. Closing asks a question while a run is going (D-018 item 15), and nobody
    answers that question at the end of a test, so a test that stops halfway must never leave a run going."""
    stop_watching_questions()  # and a watch this test left behind stops here, before the next test begins
    if isinstance(window, MainWindow):
        for run in window._length_runs:  # the reading of the lengths is stopped, never waited for: it would hold up every test
            run.cancel()
        if window._run is not None:
            window._run.cancel()
            window._run.wait(20)


def window_with_videos(qtbot: QtBot, videos: list[Path]) -> MainWindow:
    save_profile(fast_profile())
    window = MainWindow()
    qtbot.addWidget(window, before_close_func=end_the_run)
    window.profile_box.setCurrentText("fast")
    window.add_videos(videos, [])
    return window


def keeps_its_text_colour(bar: QProgressBar) -> bool:
    """The owner's wish: the text stays plain in the normal text colour past 50 %, without the white or the shadow of the system's
    drawing: at 75 % the text is drawn in exactly one colour, the text colour."""
    copy = QProgressBar()
    copy.setStyle(bar.style())
    copy.setAlignment(bar.alignment())
    copy.setRange(0, 4)
    copy.setValue(3)
    copy.setFormat("WWWW")
    copy.resize(200, 30)
    text = copy.palette().color(QPalette.ColorRole.Text)
    with_text = copy.grab().toImage()
    copy.setTextVisible(False)
    without_text = copy.grab().toImage()
    changed = {with_text.pixelColor(x, y).rgb() for x in range(with_text.width()) for y in range(with_text.height())
               if with_text.pixelColor(x, y) != without_text.pixelColor(x, y)}
    return bool(changed) and all(QColor(rgb).lightness() <= text.lightness() + 140 for rgb in changed) and isinstance(bar.style(), mainwindow.PlainProgressText)


def another_installed_font() -> str:
    """A font of this computer other than the default header font: Linux and Windows have different fonts."""
    return [family for family in QFontDatabase.families() if family != "Roboto Mono" and not family.startswith("@")
            and not QFontDatabase.isPrivateFamily(family)][0]


def test_the_title_bar_shows_the_name_and_the_version(qtbot: QtBot) -> None:
    # PY-1: the owner sees at a glance which version runs
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.windowTitle() == f"Chrono Thumbnails {program_version()}" and program_version()
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier = (application.applicationName(), application.applicationDisplayName(), application.desktopFileName())
    try:
        name_the_application(application)
        # the program gives no display name: Qt adds one to the title of every window, and the name and version belong to the
        # main window alone (D-017, 1.0.75)
        assert "Chrono Thumbnails" not in application.applicationDisplayName()  # nothing is added to a window title
        assert application.applicationName() == "chrono-thumbnails"
    finally:
        application.setApplicationName(earlier[0])
        application.setApplicationDisplayName(earlier[1])
        application.setDesktopFileName(earlier[2])



def test_colours_follow_the_system_by_default_and_a_choice_applies_at_once_and_is_saved(qtbot: QtBot,
                                                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017 (0.0.52): Follow the system, Light or Dark in the Settings window, applied at once and at the next start
    applied: list[str] = []
    monkeypatch.setattr(optionwindows, "apply_colours", applied.append)
    monkeypatch.setattr(mainwindow, "apply_colours", applied.append)
    window = MainWindow()
    qtbot.addWidget(window)
    assert applied == ["system"]
    settings = SettingsWindow(window.settings, window)
    qtbot.addWidget(settings)
    colours = settings.editors["colour_scheme"]
    assert [text for _, text in colours.spec.choices] == ["Follow the system", "Light", "Dark"]
    assert [spec.key for spec in FIELDS if spec.tab == "Settings" and spec.group == "Settings"][0] == "colour_scheme"  # the first line
    settings.changed("colour_scheme", "dark")
    assert applied == ["system", "dark"] and load_settings().program.text("colour_scheme") == "dark"
    again = MainWindow()
    qtbot.addWidget(again)
    assert applied[-1] == "dark"  # the next start


def test_apply_colours_asks_qt_for_the_scheme(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[Qt.ColorScheme] = []
    hints = QGuiApplication.styleHints()

    def ask(self: object, scheme: Qt.ColorScheme) -> None:
        asked.append(scheme)

    monkeypatch.setattr(type(hints), "setColorScheme", ask)
    for choice in ("light", "dark", "system", "nonsense"):
        colours.apply_colours(choice)
    assert asked == [Qt.ColorScheme.Light, Qt.ColorScheme.Dark, Qt.ColorScheme.Unknown, Qt.ColorScheme.Unknown]


def test_on_windows_fusion_gets_the_light_or_dark_colours_from_the_program(qtbot: QtBot) -> None:
    # D-017 (0.0.54): the Windows style draws only light; on Windows Fusion is used and the program gives it the colours
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier = QApplication.palette()
    try:
        colours.apply_colours("dark", "win32")
        assert QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 80
        assert QApplication.palette().color(QPalette.ColorRole.Text).lightness() > 180
        colours.apply_colours("light", "win32")
        assert QApplication.palette().color(QPalette.ColorRole.Window).lightness() > 180
    finally:
        colours.apply_colours("system", "linux")
        QApplication.setPalette(earlier)


def test_the_progress_bars_are_drawn_by_the_style_in_use(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017 (0.0.55): on Windows the program uses Fusion; a bar drawn by the system's native style stayed light in Dark
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier = application.style().name()
    monkeypatch.setattr(mainwindow, "_plain_progress_text", [])
    try:
        application.setStyle("Windows")
        bar = mainwindow.centred_bar(QProgressBar())
        style = bar.style()
        assert isinstance(style, mainwindow.PlainProgressText) and style.baseStyle().name().lower() == "windows"
    finally:
        application.setStyle(earlier)

def test_a_first_start_makes_the_default_profile(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    assert list_profiles() == ["Default"]
    assert not window.start_button.isEnabled() and not window.stop_button.isEnabled()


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
    assert window.stop_button.isEnabled() and not window.start_button.isEnabled()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    marks = [window._items[str(path)].text(mainwindow.MARK) for path in videos]
    assert marks == [mainwindow.DONE_MARK, mainwindow.DONE_MARK, mainwindow.FAILED_MARK]
    sizes = [window._items[str(path)].text(mainwindow.SIZE) for path in videos]
    assert sizes[:2] == [window._items[str(path)].data(mainwindow.SIZE, mainwindow.SIZE_ROLE) for path in videos[:2]]
    assert sizes[2].startswith("Failed: ")
    assert (tmp_path / "a.mp4.jpg").exists() and (tmp_path / "b.mp4.jpg").exists() and not (tmp_path / "c.mp4.jpg").exists()
    assert window.progress.value() == 3 and answers.shown == []


def test_a_profile_with_a_later_choice_starts_no_run(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    profile = fast_profile()
    save_profile(profile)
    settings = Settings()
    settings.program.set("frame_files_on", True)  # D-026: every place and name works now; a Setting of a later step stands in for one
    save_settings(settings)
    monkeypatch.setattr(sheetjob, "LATER_FLAGS", ("frame_files_on",))
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    window.add_videos([test_videos.plain], [])
    window.start_button.click()
    assert not window.running() and len(answers.shown) == 1


def test_the_videos_of_one_run_share_the_folder_of_the_run(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path,
                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    # D-026 item 3: Create a new folder for each run: one folder per Start, named after its date and time, for every video in it
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    settings = Settings()
    settings.program.set("folder_per_run", True)
    save_settings(settings)
    folder = tmp_path / "videos"
    folder.mkdir()
    videos = []
    for name in ("a.mp4", "b.mp4"):
        (folder / name).write_bytes(test_videos.plain.read_bytes())
        videos.append(folder / name)
    window = window_with_videos(qtbot, videos)
    window.start_button.click()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    folders = [path for path in folder.iterdir() if path.is_dir()]
    assert len(folders) == 1 and sorted(path.name for path in folders[0].iterdir()) == ["a.mp4.jpg", "b.mp4.jpg"]
    assert window._items[str(videos[0])].toolTip(mainwindow.SIZE) == str(folders[0] / "a.mp4.jpg") and answers.shown == []


def test_a_profile_with_the_simple_matrix_makes_its_sheet(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-022: the Simple matrix takes effect, so its run starts
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    profile = fast_profile()
    profile.set("grid_mode", "simple")
    save_profile(profile)
    video = tmp_path / "a.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    window.add_videos([video], [])
    window.start_button.click()
    assert window.running()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    assert window._items[str(video)].text(mainwindow.MARK) == mainwindow.DONE_MARK
    assert (tmp_path / "a.mp4.jpg").exists() and answers.shown == []


def test_the_queue_takes_each_video_once_and_moves_removes_and_clears(qtbot: QtBot, test_videos: VideoSamples) -> None:
    window = window_with_videos(qtbot, [test_videos.plain, test_videos.broken])
    window.add_videos([test_videos.plain], [test_videos.folder])
    names = [path.name for path in window.queued_paths()]
    assert names.count("plain.mp4") == 1 and len(names) == len(set(names))
    last = window.queue.topLevelItem(window.queue.topLevelItemCount() - 1)
    assert last is not None
    last.setSelected(True)
    window.up_button.click()
    assert str(window.queued_paths()[-2]) == last.text(mainwindow.FILE)
    window.remove_button.click()
    assert last.text(mainwindow.FILE) not in [str(path) for path in window.queued_paths()]
    window.clear_button.click()
    assert window.queued_paths() == [] and not window.start_button.isEnabled()


def test_closing_during_a_run_asks_the_same_question_as_stop(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018 item 15: the window's cross is the only way out, so it asks what Stop asks and holds the run while it asks
    release = threading.Event()

    def held_sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
        release.wait(5)
        raise Cancelled

    monkeypatch.setattr(mainwindow, "make_sheet", held_sheet)
    window = window_with_videos(qtbot, [test_videos.plain])
    window.show()
    window.start_button.click()
    run = window._run
    assert run is not None
    asked: list[tuple[str, str, str]] = []

    def look(box: QMessageBox) -> None:
        default, escape = box.defaultButton(), box.escapeButton()
        assert default is not None and escape is not None
        asked.append((box.text(), default.text().replace("&", ""), escape.text().replace("&", "")))
        assert run.held  # the run stands still while the question stands
        answer_the_question(box, "Continue processing")

    when_the_question_stands(look)
    window.close()
    assert asked == [("Are you sure you want to abort the running process?", "Continue processing", "Continue processing")]
    assert window.isVisible() and window.running() and not run.held  # the window stays and the run goes on
    assert not run.cancelled.is_set()

    when_the_question_stands(lambda box: answer_the_question(box, "Yes, abort"))
    release.set()
    window.close()
    assert not window.isVisible() and run.cancelled.is_set()  # Yes, abort ends the run and lets the window close
    assert run.wait(20)  # the run's own thread is over before the test goes on
    qtbot.waitUntil(lambda: not window.running(), timeout=5000)
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)  # and so is the reading of the lengths


def test_closing_after_yes_abort_is_not_asked_about_again(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018 item 15: a run that was already thrown away is on its way out, so the cross never asks about it a second time
    release = threading.Event()

    def held_sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
        release.wait(5)
        raise Cancelled

    monkeypatch.setattr(mainwindow, "make_sheet", held_sheet)
    window = window_with_videos(qtbot, [test_videos.plain])
    window.show()
    window.start_button.click()
    run = window._run
    assert run is not None
    press_stop(window, abort=True)  # Stop, and the person throws the run away
    assert run.cancelled.is_set() and window._run is run  # the run is ending but the window still holds it
    asked: list[BackgroundRun] = []

    def never(one: BackgroundRun) -> bool:  # stands in for the question, so nothing can stand waiting in this test
        asked.append(one)
        return True

    monkeypatch.setattr(window, "ask_to_abort", never)
    release.set()
    window.close()
    assert asked == [] and not window.isVisible()  # nothing is asked, and the window simply closes
    assert run.wait(20)
    qtbot.waitUntil(lambda: not window.running(), timeout=5000)
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)


def test_escape_on_the_closing_question_keeps_the_window_and_the_run(qtbot: QtBot, test_videos: VideoSamples,
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018 item 15: a stray Esc while the cross asks never throws a run away and never closes the program
    release = threading.Event()

    def held_sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
        release.wait(5)
        raise Cancelled

    monkeypatch.setattr(mainwindow, "make_sheet", held_sheet)
    window = window_with_videos(qtbot, [test_videos.plain])
    window.show()
    window.start_button.click()
    run = window._run
    assert run is not None
    buttons: list[list[str]] = []

    def press_escape(box: QMessageBox) -> None:
        buttons.append(sorted(button.text().replace("&", "") for button in box.buttons()))
        escape = box.escapeButton()
        assert escape is not None and escape.text().replace("&", "") == "Continue processing"  # what Esc answers with
        QTest.keyClick(box, Qt.Key.Key_Escape)

    when_the_question_stands(press_escape)
    window.close()
    assert buttons == [["Continue processing", "Yes, abort"]]  # the cross asks what Stop asks, not a Yes and No question
    assert window.isVisible() and not run.cancelled.is_set() and not run.held
    release.set()
    run.cancel()
    assert run.wait(20)  # the run's own thread is over before the test lets go of it, so it leaves nothing behind
    qtbot.waitUntil(lambda: not window.running(), timeout=5000)
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)


def test_the_editor_has_every_field_and_marks_the_later_ones(qtbot: QtBot) -> None:
    # decision D-008: every field in the dialogs from the start
    save_profile(Profile("Mine"))
    editor = ProfileEditor("Mine", Settings())
    qtbot.addWidget(editor)
    shown = [spec for spec in PROFILE_FIELDS if spec.shown]
    assert set(editor.editors) == {spec.key for spec in shown}
    for spec in shown:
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
    time_text = editor.editors["time_on"].widget
    assert isinstance(time_text, QCheckBox)
    time_text.setChecked(False)
    editor.names.setCurrentRow(1)
    assert len(answers.shown) == 1 and editor.current_name() == "B"
    assert load_profile("A").profile.values["time_on"] is True


def test_new_copy_rename_and_delete(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    names = iter(["New one", "Copied", "Renamed"])
    def typed_name(parent: QWidget, title: str, label: str, text: str = "") -> tuple[str, bool]:
        return next(names), True

    monkeypatch.setattr(profileeditor, "ask_text", typed_name)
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
    assert "".join(Path(str(path)).stem for path in window.queued_paths()) == expected
    assert sorted(window.queue.indexOfTopLevelItem(item) for item in window.queue.selectedItems()) == sorted(expected.index(str(row)) for row in selected)


def test_a_copy_after_discard_holds_the_saved_values(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Discard)
    def typed_name(parent: QWidget, title: str, label: str, text: str = "") -> tuple[str, bool]:
        return "Copied", True
    monkeypatch.setattr(profileeditor, "ask_text", typed_name)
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

    monkeypatch.setattr(profileeditor, "ask_text", rename)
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

    monkeypatch.setattr(profileeditor, "ask_text", typed_name)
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
    window.settings.include_subfolders = subfolders  # said in the Add Folders window, kept there (D-018 item 16)
    mime = dragged([folder])
    assert drag_enter(window, mime).isAccepted()
    assert drop(window, mime).isAccepted()
    assert [path.name for path in window.queued_paths()] == expected
    assert window.settings.last_folder == str(folder)
    lengths_read(qtbot, window)


def test_dropped_files_add_the_videos_and_leave_other_files_out_silently(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-014: the message under the list is only for real errors; a file that is no video, or an add without videos, is none
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [])
    drop(window, dragged([folder / "notes.txt", folder / "a.mp4"]))
    assert [path.name for path in window.queued_paths()] == ["a.mp4"]
    assert window.message.text() == "" and window.message.isHidden()
    assert window.settings.last_folder == str(folder)
    drop(window, dragged([folder / "notes.txt"]))
    assert window.message.text() == "" and window.message.isHidden()
    empty = tmp_path / "empty"
    empty.mkdir()
    window.add_videos([], [empty])
    assert window.message.text() == "" and window.message.isHidden()
    drop(window, dragged([tmp_path / "gone" / "missing.mp4"]))
    assert window.message.text() == f"{tmp_path / 'gone' / 'missing.mp4'}: not found"  # a real error is still reported
    drop(window, dragged([folder / "notes.txt"]))
    assert window.message.text() == "" and window.message.isHidden()  # the next add without errors clears it
    assert window.settings.last_folder == str(folder)  # a file that does not exist sets no folder
    lengths_read(qtbot, window)



def test_add_files_leaves_files_that_are_no_video_out_silently(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path,
                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    # D-014: Add Files follows the same rule as a drop; "All files" in the dialog lets a person pick any file
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [])

    def chosen(*arguments: object) -> list[str]:
        return [str(folder / "notes.txt"), str(folder / "a.mp4")]

    monkeypatch.setattr(mainwindow, "ask_open_files", chosen)
    window.add_files_button.click()
    assert [path.name for path in window.queued_paths()] == ["a.mp4"]
    assert window.message.text() == "" and window.message.isHidden()
    lengths_read(qtbot, window)


def test_a_dropped_address_that_is_no_local_file_and_no_web_link_is_named_under_the_list(qtbot: QtBot, test_videos: VideoSamples,
                                                                                         tmp_path: Path) -> None:
    # D-014 item 6: an address that is no file on this computer and no web link (D-027): the person is told, the files in the same
    # drop are added
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [])
    link = QMimeData()
    link.setUrls([QUrl("smb://example.com/clip.mp4")])
    assert drag_enter(window, link).isAccepted()
    assert drop(window, link).isAccepted()
    assert window.message.text() == "smb://example.com/clip.mp4: not a file or folder on this computer" and not window.message.isHidden()
    both = QMimeData()
    both.setUrls([QUrl.fromLocalFile(str(folder / "a.mp4")), QUrl("smb://example.com/clip.mp4")])
    drop(window, both)
    assert [str(path) for path in window.queued_paths()] == [str(folder / "a.mp4")]
    assert window.message.text() == "smb://example.com/clip.mp4: not a file or folder on this computer"
    window.resize(1000, 600)
    long_link = QMimeData()
    long_link.setUrls([QUrl("smb://example.com/image.jpg?" + "x" * 1500 + "&end=1")])
    drop(window, long_link)  # a long address is shortened in the middle: it cannot wrap and would widen the window off the screen
    assert window.message.text().startswith("smb://example.com/image.jpg?x") and "…" in window.message.text()
    assert "x&end=1: not a file" in window.message.text() and window.minimumSizeHint().width() < 1000
    lengths_read(qtbot, window)


def test_a_dropped_web_link_is_added_as_a_video(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, web_videos: str) -> None:
    # D-014 item 6 and D-027: a web link is a video by web address: the File column shows it, its length and size are read
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [])
    window.settings.last_folder = "/before"
    address = web_videos + "plain.mp4"
    both = QMimeData()
    both.setUrls([QUrl(address), QUrl.fromLocalFile(str(folder / "a.mp4"))])
    assert drag_enter(window, both).isAccepted()
    assert drop(window, both).isAccepted()
    assert [str(path) for path in window.queued_paths()] == [str(folder / "a.mp4"), address]
    assert window.message.text() == "" and window.message.isHidden()
    row = window.queue.topLevelItem(1)
    assert row is not None and row.text(mainwindow.FILE) == address and row.text(mainwindow.SIZE) == "?"
    lengths_read(qtbot, window)
    assert row.text(mainwindow.LENGTH) == "00:00:03"
    assert row.text(mainwindow.SIZE) == mainwindow.size_text(test_videos.plain.stat().st_size)  # the size the server told
    drop(window, both)
    assert len(window.queued_paths()) == 2  # a web address already in the list is not added again
    lengths_read(qtbot, window)


def test_add_url_adds_every_web_address_and_names_the_other_lines(qtbot: QtBot, web_videos: str, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-027: one address per line; an empty line is nothing, a line that is no web address is named under the list
    window = window_with_videos(qtbot, [])
    typed = f"  {web_videos}plain.mp4  \n\n{web_videos}missing.mp4\nclip.mp4\nftp://127.0.0.1:1/a.mp4"

    def dialog(*arguments: object) -> tuple[str, bool]:
        return typed, True

    monkeypatch.setattr(mainwindow, "ask_lines", dialog)
    window.add_url_button.click()
    assert [str(path) for path in window.queued_paths()] == [f"{web_videos}plain.mp4", f"{web_videos}missing.mp4", "ftp://127.0.0.1:1/a.mp4"]
    assert window.message.text() == "clip.mp4: not a web address of a video"
    lengths_read(qtbot, window)  # no test reaches the network: the addresses are of this computer only
    rows = window.queue_items()
    assert [row.text(mainwindow.LENGTH) for row in rows] == ["00:00:03", "unreadable", "unreadable"]
    assert rows[1].text(mainwindow.SIZE) == "?"  # a size that cannot be read stays unknown

def test_a_dropped_video_already_in_the_queue_is_not_added_again(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    folder = drop_folder(tmp_path, test_videos)
    window = window_with_videos(qtbot, [folder / "a.mp4"])
    window.settings.include_subfolders = True
    drop(window, dragged([folder / "a.mp4", folder]))
    assert [path.name for path in window.queued_paths()] == ["a.mp4", "b.mp4"]
    lengths_read(qtbot, window)


def test_a_drop_during_a_run_is_not_taken(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = drop_folder(tmp_path, test_videos)
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)  # a failure closes the window during the run: its question is answered
    release = threading.Event()

    def held_sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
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
    before = window.queued_paths()
    drop(window, no_path)  # D-014 (0.0.48): taken, so the person is told, and nothing is added
    assert window.queued_paths() == before and window.message.text() == "file://: not a file or folder on this computer"
    assert window.queue.styleSheet() == ""
    lengths_read(qtbot, window)


# --- the windows of the reference program (D-015) -----------------------------------------------------------------------------


def test_every_smaller_window_opens_from_its_button_and_holds_its_fields(qtbot: QtBot) -> None:
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    for window, button in editor.window_buttons.items():
        button.click()
        assert editor.windows[window].isVisible()
        for spec in (spec for spec in FIELDS if spec.tab == window and spec.shown):
            assert editor.windows[window].isAncestorOf(editor.editors[spec.key].widget)
        editor.windows[window].close()


def test_closing_the_editor_closes_its_smaller_windows(qtbot: QtBot) -> None:
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    editor.window_buttons["Miscellaneous"].click()
    assert editor.windows["Miscellaneous"].isVisible()
    editor.close()
    assert not any(window.isVisible() for window in editor.windows.values())


def font_dialog_answer(change: Callable[[QFontDialog], None] | None) -> Callable[[QFontDialog], int]:
    """Stands in for the person in the font dialog: makes the change, if any, and presses OK."""

    def answer(dialog: QFontDialog) -> int:
        if change is not None:
            change(dialog)
        return QDialog.DialogCode.Accepted.value

    return answer


def test_ok_without_a_change_keeps_the_font_and_closing_closes_the_preview(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, test_videos: VideoSamples,
                                                                          tmp_path: Path) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Discard)  # a failure leaves changes: closing then asks, and is answered
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()

    choose_font = [button for button in editor.editors["header_font"].widget.findChildren(QPushButton)][0]
    monkeypatch.setattr(QFontDialog, "exec", font_dialog_answer(None))  # OK on what the dialog shows, a stand-in when the font is not there
    choose_font.click()
    assert not editor.dirty and editor.current("header_font") == "Roboto Mono" and editor.current("header_bold") is True
    shown: list[QFont] = []

    def pick_the_shown_font(dialog: QFontDialog) -> None:
        shown.append(dialog.currentFont())
        dialog.setCurrentFont(QFont(another_installed_font()))
        dialog.setCurrentFont(shown[0])  # chosen on purpose, after looking at another: it is saved, also when it is the stand-in

    monkeypatch.setattr(QFontDialog, "exec", font_dialog_answer(pick_the_shown_font))
    choose_font.click()
    assert editor.dirty and (editor.current("header_font"), editor.current("header_bold")) == (shown[0].family(), shown[0].bold())
    editor.show_profile("A")  # back to the saved profile, so closing asks nothing
    folder = tmp_path / "videos"
    folder.mkdir()
    video = folder / "clip.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    editor.preview(video)
    qtbot.waitUntil(lambda: editor.last_preview is not None and editor.last_preview.isVisible(), timeout=15000)
    qtbot.waitUntil(lambda: editor._preview is None, timeout=5000)
    editor.close()
    assert editor.last_preview is not None and not editor.last_preview.isVisible()


def test_radio_buttons_a_change_menu_and_choose_font_edit_the_profile(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    matrix = editor.editors["grid_mode"].widget  # the Matrix Type is a dropdown since 0.0.68 (D-015)
    assert isinstance(matrix, QComboBox)
    matrix.setCurrentText("Special Matrix")
    corner = editor.editors["time_corner"].widget
    assert isinstance(corner, QPushButton) and corner.text() == "Change (Bottom Right)"
    menu = corner.menu()
    assert menu is not None
    [action for action in menu.actions() if action.text() == "Top Left"][0].trigger()
    assert corner.text() == "Change (Top Left)"
    other = another_installed_font()
    chosen = QFont(other)
    chosen.setPointSize(31)
    chosen.setBold(False)

    def pick(dialog: QFontDialog) -> None:
        dialog.setCurrentFont(chosen)

    monkeypatch.setattr(QFontDialog, "exec", font_dialog_answer(pick))
    [button for button in editor.editors["header_font"].widget.findChildren(QPushButton)][0].click()
    editor.save_button.click()
    values = load_profile("A").profile.values
    assert (values["grid_mode"], values["time_corner"]) == ("special", "top_left")
    assert (values["header_font"], values["header_font_size"], values["header_bold"]) == (other, 31, False)


def test_a_click_on_a_variable_puts_it_at_the_cursor_and_tab_moves_on(qtbot: QtBot) -> None:
    # D-020: the header text over the whole width; the variables below it are links that put themselves where the cursor is
    register_bundled_fonts()  # as the program does at its start, whatever test ran before
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    field = editor.editors["header_template"].widget
    text = field.findChildren(QPlainTextEdit)[0]
    links = [label for label in field.findChildren(QLabel) if "<a " in label.text()][0]
    assert text.toPlainText() == DEFAULT_TEMPLATE and text.tabChangesFocus()
    typing = QFontMetrics(text.font())
    assert typing.horizontalAdvance("i") == typing.horizontalAdvance("W")  # what lines up while typing lines up on the sheet
    assert [variable for variable, _ in VARIABLES] == [part.split(">")[1].split("<")[0] for part in links.text().split("<a ")[1:]]
    cursor = text.textCursor()
    cursor.setPosition(len("File Name  : "))
    text.setTextCursor(cursor)
    links.linkHovered.emit("6")
    assert links.toolTip().startswith("FPS:")
    links.linkActivated.emit("6")  # what a click on %fps% sends
    assert editor.dirty and editor.current("header_template") == DEFAULT_TEMPLATE.replace("File Name  : ", "File Name  : %fps%", 1)
    links.linkActivated.emit("99")  # no variable: nothing happens
    editor.save_button.click()
    assert load_profile("A").profile.values["header_template"] == editor.current("header_template")


def test_the_header_text_and_its_font_are_two_sections_one_under_the_other(qtbot: QtBot) -> None:
    # D-020, the owner's design: "Header text" with the box and the variables; below it a section without title for font, color, position
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.resize(1300, 900)  # narrower than the Options page: it must scroll, not squeeze
    editor.show()
    QApplication.processEvents()
    text_box = editor.editors["header_template"].widget.parentWidget()
    font_box = editor.editors["header_font"].widget.parentWidget()
    assert isinstance(text_box, QGroupBox) and isinstance(font_box, QGroupBox) and text_box is not font_box
    assert (text_box.title(), font_box.title()) == ("Header text", "")
    assert font_box.y() > text_box.y() and font_box.x() == text_box.x()
    assert editor.editors["header_colour"].widget.parentWidget() is font_box and editor.editors["header_position"].widget.parentWidget() is font_box
    assert editor.editors["header_template"].widget.width() > text_box.width() - 30  # the box takes the whole width of its section
    assert not [box for box in editor.findChildren(QGroupBox) if box.title() == "Technical details"]
    assert editor.options.width() >= editor.options.minimumSizeHint().width()  # a narrow window scrolls, it never squeezes the groups


def screen_of(monkeypatch: pytest.MonkeyPatch, width: int, height: int) -> None:
    """The test screen as large as a real one: the offscreen screen of the tests is only 800 x 800."""
    def available(screen: QScreen) -> QRect:
        return QRect(0, 0, width, height)

    monkeypatch.setattr(QScreen, "availableGeometry", available)


def test_the_options_are_one_column_at_their_own_size_and_the_other_groups_open_by_buttons(qtbot: QtBot,
                                                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015 (0.0.68): one column of groups; only the chosen Matrix Type's section is shown; Effects opens by a button
    screen_of(monkeypatch, 1920, 1040)
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    qtbot.waitExposed(editor)
    boxes = {box.title(): box for box in editor.options.findChildren(QGroupBox)}
    # Background has a window of its own since 1.0.75 (D-015), so it is no longer a group of this column
    order = ["Matrix Type", "Automatic Matrix", "Simple Matrix", "Special Matrix", "Sheet", "Header text", ""]
    assert sorted(boxes) == sorted(order)
    assert boxes["Automatic Matrix"].isVisibleTo(editor.options)  # the chosen type
    assert not boxes["Simple Matrix"].isVisibleTo(editor.options) and not boxes["Special Matrix"].isVisibleTo(editor.options)
    matrix = editor.editors["grid_mode"].widget
    assert isinstance(matrix, QComboBox)
    matrix.setCurrentText("Simple Matrix")
    assert boxes["Simple Matrix"].isVisibleTo(editor.options) and not boxes["Automatic Matrix"].isVisibleTo(editor.options)
    matrix.setCurrentText("Automatic Matrix")
    editor.dirty = False  # the switch back leaves nothing to save, so closing the editor asks nothing
    QApplication.processEvents()  # the groups take their new places after the section was swapped
    order = [title for title in order if title not in ("Simple Matrix", "Special Matrix")]
    corners = [boxes[title].mapTo(editor.options, boxes[title].rect().topLeft()) for title in order]
    assert len({corner.x() for corner in corners}) == 1 and [corner.y() for corner in corners] == sorted(corner.y() for corner in corners)
    for title in order:
        box = boxes[title]
        assert box.height() == box.sizeHint().height(), title  # no group is stretched
    scroll = editor.options_scroll
    assert not scroll.horizontalScrollBar().isVisible() and not scroll.verticalScrollBar().isVisible()
    assert editor.size() == editor.natural_size() and editor.width() <= 1000 and editor.height() <= 1000
    assert [button.text() for button in editor.window_buttons.values()] == ["Effects", "Timeline Control", "Miscellaneous", "Background"]
    widths = {button.width() for button in editor.window_buttons.values()}
    assert widths == {max(button.sizeHint().width() for button in editor.window_buttons.values())}
    for window, groups in (("Effects", ["Tile Effects", "Other Effects"]),):
        assert [box.title() for box in editor.windows[window].findChildren(QGroupBox)] == groups


def test_in_a_wider_profile_window_the_groups_widen_and_the_buttons_keep_their_width_at_the_right_edge(qtbot: QtBot,
                                                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015: the button bar has a fixed width at the right; what lies between the profile list and it belongs to the groups
    screen_of(monkeypatch, 1920, 1040)
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    qtbot.waitExposed(editor)
    buttons = list(editor.window_buttons.values())
    width = buttons[0].width()
    group = [box for box in editor.options.findChildren(QGroupBox) if box.title() == "Automatic Matrix"][0]
    narrow = group.width()
    editor.resize(editor.width() + 300, editor.height())
    QApplication.processEvents()
    assert group.width() == narrow + 300 and all(button.width() == width for button in buttons)
    layout = editor.layout()
    assert layout is not None
    right_edge = buttons[0].mapTo(editor, buttons[0].rect().topRight()).x()
    assert editor.width() - 1 - right_edge == layout.contentsMargins().right()


def test_in_a_narrow_profile_window_the_groups_scroll_and_the_buttons_stay_in_view(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015: the button bar is never scrolled out of view, whatever the window's width
    screen_of(monkeypatch, 700, 1040)  # narrower than the window needs, the only way it is narrow since 1.1.83
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    qtbot.waitExposed(editor)
    width = editor.button_bar.width()
    QApplication.processEvents()
    assert editor.options_scroll.horizontalScrollBar().isVisible()
    assert not editor.options_scroll.isAncestorOf(editor.button_bar) and editor.button_bar.width() == width
    for corner in (editor.button_bar.rect().topRight(), editor.button_bar.rect().bottomLeft()):
        assert editor.rect().contains(editor.button_bar.mapTo(editor, corner))
    assert all(button.width() >= button.sizeHint().width() for button in editor.window_buttons.values())  # no caption is cut


def test_a_size_saved_for_another_layout_of_the_profile_window_is_not_used(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015: the 0.0.29 window was about 1460 wide; the one column of 0.0.30 opens at its own natural size
    screen_of(monkeypatch, 1920, 1040)
    save_profile(Profile("A"))
    first = ProfileEditor("A", Settings())
    qtbot.addWidget(first)
    first.show()
    qtbot.waitExposed(first)
    first.resize(780, 700)
    settings = Settings()
    first.settings = settings
    first.close()
    assert settings.profile_window_layout == profileeditor.WINDOW_LAYOUT
    settings.profile_window_layout = profileeditor.WINDOW_LAYOUT - 1  # as saved by the layout before
    editor = ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.show()
    qtbot.waitExposed(editor)
    assert editor.size() == editor.natural_size() != QSize(780, 700)


def test_the_four_move_buttons_move_the_chosen_rows(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 15: Top, Up, Down and Bottom stand above the list and move every chosen row
    window = MainWindow()
    qtbot.addWidget(window)
    names = ["a.mp4", "b.mp4", "c.mp4", "d.mp4"]
    for name in names:
        (tmp_path / name).write_bytes(b"v")
        window.add_videos([tmp_path / name], [])

    def order() -> list[str]:
        return [Path(str(path)).name for path in window.queued_paths()]

    def choose(*wanted: str) -> None:
        for item in window.queue_items():
            item.setSelected(Path(str(item.data(mainwindow.FILE, mainwindow.PATH_ROLE))).name in wanted)

    choose("c.mp4")
    window.up_button.click()
    assert order() == ["a.mp4", "c.mp4", "b.mp4", "d.mp4"]
    window.down_button.click()
    assert order() == names
    window.top_button.click()
    assert order() == ["c.mp4", "a.mp4", "b.mp4", "d.mp4"]
    window.bottom_button.click()
    assert order() == ["a.mp4", "b.mp4", "d.mp4", "c.mp4"]
    choose("a.mp4", "d.mp4")  # two rows that do not stand together keep their own order and move together
    window.bottom_button.click()
    assert order() == ["b.mp4", "c.mp4", "a.mp4", "d.mp4"]
    window.top_button.click()
    assert order() == ["a.mp4", "d.mp4", "b.mp4", "c.mp4"]
    assert [item.isSelected() for item in window.queue_items()] == [True, True, False, False]  # the moved rows stay chosen
    window.top_button.click()  # at the top already: nothing moves
    assert order() == ["a.mp4", "d.mp4", "b.mp4", "c.mp4"]
    window.up_button.click()  # a block at the top cannot move up either
    assert order() == ["a.mp4", "d.mp4", "b.mp4", "c.mp4"]
    window.down_button.click()  # two chosen rows move one place together
    assert order() == ["b.mp4", "a.mp4", "d.mp4", "c.mp4"]
    assert [item.isSelected() for item in window.queue_items()] == [False, True, True, False]
    choose("b.mp4", "c.mp4")  # chosen rows with others in between keep their distance when they move
    window.up_button.click()
    assert order() == ["b.mp4", "a.mp4", "c.mp4", "d.mp4"]
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_the_move_buttons_are_off_without_a_chosen_row_and_show_a_sign(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 15: the four are off while nothing is chosen, while a sort is on and during a run; their sign is drawn, not typed
    window = MainWindow()
    qtbot.addWidget(window)
    movers = (window.top_button, window.up_button, window.down_button, window.bottom_button)
    assert not any(button.isEnabled() for button in movers)  # an empty list
    for button in movers:
        assert button.text() == "" and not button.icon().isNull()  # a drawn sign, so no font can leave the button empty
        drawn = button.icon().pixmap(QSize(14, 14)).toImage()
        assert any(drawn.pixelColor(x, y).alpha() for x in range(14) for y in range(14))  # the sign is really drawn
        assert button.toolTip()  # every button says what it does
    (tmp_path / "a.mp4").write_bytes(b"v")
    window.add_videos([tmp_path / "a.mp4"], [])
    assert not any(button.isEnabled() for button in movers)  # a row, but none chosen
    window.queue_items()[0].setSelected(True)
    assert all(button.isEnabled() for button in movers)
    window.sort_name_button.click()  # a sort takes the order over
    assert not any(button.isEnabled() for button in movers)
    window.sort_name_button.click()
    window.sort_name_button.click()  # off again
    assert all(button.isEnabled() for button in movers)
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_the_buttons_beside_the_list_stand_in_their_groups(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 15: Start and Stop first, then Remove, Clear Completed and Clear All; the two list files moved to the bottom
    # row in 1.0.76 (D-018 item 16)
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    wanted = [window.start_button, window.stop_button, window.remove_button, window.clear_completed_button, window.clear_button]
    def place(widget: QWidget) -> QRect:
        return QRect(widget.mapTo(window, QPoint(0, 0)), widget.size())

    tops = [place(button).top() for button in wanted]
    assert tops == sorted(tops) and len(set(tops)) == len(tops)  # one under the other, in this order, never two side by side
    assert all(place(one).bottom() < place(other).top() for one, other in zip(wanted, wanted[1:], strict=False))
    assert all(place(button).left() >= place(window.queue).right() for button in wanted)  # all of them right of the list
    movers = [window.top_button, window.up_button, window.down_button, window.bottom_button]
    assert all(place(button).bottom() <= place(window.queue).top() for button in movers)  # the four stand above the list
    lefts = [place(button).left() for button in movers]
    assert lefts == sorted(lefts) and len(set(lefts)) == len(lefts)  # Top, Up, Down, Bottom from left to right
    # "Sort:" says what the two buttons beside it are for, directly left of Name (D-018 item 15)
    assert window.sort_label.text() == "Sort:"
    on_the_line = [place(window.bottom_button), place(window.sort_label), place(window.sort_name_button), place(window.sort_date_button)]
    assert [one.left() for one in on_the_line] == sorted(one.left() for one in on_the_line)
    assert on_the_line[1].right() < on_the_line[2].left()  # the label stands before the Name button
    assert place(window.sort_label).top() < place(window.queue).top()  # on the Items line, above the list
    middle, beside = place(window.sort_label).center().y(), place(window.sort_name_button).center().y()
    assert abs(middle - beside) <= 2  # on the same row as the button it belongs to, not above or below it
    assert window.sort_label.isVisible()  # the window is shown in this test, so the label must be on screen
    # the air between the two groups of the column: Start and Stop, then the three that change the list (D-018 item 15)
    gaps = [place(other).top() - place(one).bottom() for one, other in zip(wanted, wanted[1:], strict=False)]
    assert gaps[1] > gaps[0]  # after Stop there is more room than inside a group
    # the home screen of 1.0.76: the profile above the list, Items at the right of the Progress line, the list files below
    assert place(window.profile_box).bottom() <= place(window.queue).top()
    assert place(window.profile_box).right() < place(window.top_button).left()
    assert window.profile_box.width() >= 2 * window.profile_box.sizeHint().width()  # twice as wide as it needs
    assert place(window.items_label).top() >= place(window.queue).bottom()
    assert place(window.items_label).right() >= place(window.queue).right() - 4  # at the right end of that line
    assert place(window.items_label).left() > place(window.done_label).right() + 200  # far from Progress, not beside it
    for button in (window.import_list_button, window.export_list_button):
        assert place(button).left() < place(window.queue).right()  # not in the column beside the list any more
    for button in (window.add_folders_button, window.add_files_button, window.add_url_button, window.import_list_button,
                   window.export_list_button):
        assert place(button).top() > place(window.progress).bottom()  # the bottom row, under the bar
    lefts = [place(button).left() for button in (window.add_folders_button, window.add_files_button, window.add_url_button,
                                                 window.import_list_button, window.export_list_button)]
    assert lefts == sorted(lefts) and len(set(lefts)) == len(lefts)  # in that order from left to right
    assert abs(place(window.parallel_box).right() - place(window.queue).right()) <= 4  # it ends at the list's right edge
    assert abs(place(window.add_folders_button).left() - place(window.queue).left()) <= 4  # the row is as wide as the list
    air = place(window.parallel_label).left() - place(window.export_list_button).right()
    assert air > 200  # and stands apart from the list files, at the other end of the row
    inside = place(window.add_files_button).left() - place(window.add_folders_button).right()
    between = place(window.import_list_button).left() - place(window.add_url_button).right()
    assert between > inside + 8  # air between the videos and the list files (D-018 item 16)
    assert window.progress.isTextVisible() and "%p" in window.progress.format()  # the percentage stands in the bar
    # left of the two sorts, with air between the two sets (D-018 item 15)
    assert place(window.bottom_button).right() + 8 < place(window.sort_label).left()  # air between the two sets
    assert place(window.sort_name_button).right() < place(window.sort_date_button).left()
    assert window.start_button.text() == "Start" and window.stop_button.text() == "Stop"
    assert not any(button.text() in ("Cancel", "Exit") for button in window.findChildren(QPushButton))  # no Cancel, no Exit


def test_which_button_beside_the_list_is_usable_when(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 15: the grey rules of the seven buttons beside the list
    window = MainWindow()
    qtbot.addWidget(window)
    def usable() -> dict[str, bool]:
        return {button.text(): button.isEnabled() for button in
                (window.start_button, window.stop_button, window.remove_button, window.clear_completed_button,
                 window.clear_button, window.import_list_button, window.export_list_button)}
    assert usable() == {"Start": False, "Stop": False, "Remove": False, "Clear Completed": False, "Clear All": False,
                        "Import List": True, "Export List": False}  # an empty list
    (tmp_path / "a.mp4").write_bytes(b"v")
    window.add_videos([tmp_path / "a.mp4"], [])
    assert usable() == {"Start": True, "Stop": False, "Remove": False, "Clear Completed": False, "Clear All": True,
                        "Import List": True, "Export List": True}
    window.queue_items()[0].setSelected(True)
    assert usable()["Remove"]
    window.queue_items()[0].setText(mainwindow.MARK, mainwindow.DONE_MARK)  # a video that is done
    window.update_buttons()
    assert usable()["Clear Completed"]  # now the button can be used
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_a_run_leaves_only_stop_and_export_list_usable(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 15: during a run only Stop and Export List can be used; the list can be written out while videos are worked on
    video = tmp_path / "a.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    window = window_with_videos(qtbot, [video])
    qtbot.waitUntil(lambda: window._items[str(video)].text(mainwindow.LENGTH) != "", timeout=15000)
    window.queue_items()[0].setSelected(True)
    window.start_button.click()
    assert window.running()
    window.queue_items()[0].setText(mainwindow.MARK, mainwindow.DONE_MARK)  # a row that is done, as after a first run
    window.update_buttons()
    assert window.stop_button.isEnabled() and window.export_list_button.isEnabled()
    for button in (window.start_button, window.remove_button, window.clear_button, window.clear_completed_button,
                   window.import_list_button, window.top_button, window.up_button, window.down_button, window.bottom_button,
                   window.sort_name_button, window.sort_date_button):
        assert not button.isEnabled(), button.text() or button.toolTip()
    assert not window.sort_label.isEnabled()  # the word "Sort:" goes grey with its buttons (D-018 item 15)
    qtbot.waitUntil(lambda: not window.running(), timeout=20000)
    assert window.start_button.isEnabled() and not window.stop_button.isEnabled()
    assert window.sort_label.isEnabled() and window.sort_name_button.isEnabled()  # the sorts come back when the run is over
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_stop_holds_the_run_while_it_asks_and_continue_lets_it_go_on(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 15: Stop holds the run at once; Continue processing lets it go on where it stands
    videos = []
    for name in ("a.mp4", "b.mp4", "c.mp4"):
        (tmp_path / name).write_bytes(test_videos.plain.read_bytes())
        videos.append(tmp_path / name)
    window = window_with_videos(qtbot, videos)
    qtbot.waitUntil(lambda: all(window._items[str(path)].text(mainwindow.LENGTH) for path in videos), timeout=20000)
    window.parallel_box.setValue(1)
    window.start_button.click()
    held: list[bool] = []
    run = window._run
    assert run is not None

    def watch() -> None:
        held.append(run.held)  # the run is held while the question stands

    QTimer.singleShot(0, watch)
    asked = press_stop(window, abort=False)
    assert asked == "Are you sure you want to abort the running process?"
    assert held == [True]
    assert not run.held and window.running()  # Continue processing: the run goes on where it stood
    qtbot.waitUntil(lambda: not window.running(), timeout=30000)
    assert [window._items[str(path)].text(mainwindow.MARK) for path in videos] == [mainwindow.DONE_MARK] * 3
    assert window.start_button.isEnabled() and not window.stop_button.isEnabled()
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_stop_with_yes_abort_ends_the_run(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 15: Yes, abort ends the run, as Cancel did
    videos = []
    for name in ("a.mp4", "b.mp4", "c.mp4", "d.mp4"):
        (tmp_path / name).write_bytes(test_videos.plain.read_bytes())
        videos.append(tmp_path / name)
    window = window_with_videos(qtbot, videos)
    qtbot.waitUntil(lambda: all(window._items[str(path)].text(mainwindow.LENGTH) for path in videos), timeout=20000)
    window.parallel_box.setValue(1)
    window.start_button.click()
    assert press_stop(window, abort=True) == "Are you sure you want to abort the running process?"
    qtbot.waitUntil(lambda: not window.running(), timeout=30000)
    assert window._run is None  # the window keeps no run after an abort
    assert not all((tmp_path / f"{name.name}.jpg").exists() for name in videos)  # the run did not go through every video
    marks = [window._items[str(path)].text(mainwindow.MARK) for path in videos]
    assert any(mark != mainwindow.DONE_MARK for mark in marks)  # the videos that were cut off are not marked done
    assert window.start_button.isEnabled() and not window.stop_button.isEnabled()
    assert window.clear_button.isEnabled() and window.import_list_button.isEnabled()  # the list can be worked with again
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_yes_abort_also_ends_a_run_that_took_over_while_the_question_stood(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 15: the videos may end and Combine may take the run over while the question stands; Yes, abort ends that one too
    video = tmp_path / "a.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    window = window_with_videos(qtbot, [video])
    qtbot.waitUntil(lambda: window._items[str(video)].text(mainwindow.LENGTH) != "", timeout=20000)
    window.start_button.click()
    first = window._run
    assert first is not None
    later = BackgroundRun([video], lambda path, cancelled, run: None, 1)  # stands in for the Combine run that takes over

    def answer(box: QMessageBox) -> None:
        window._run = later  # the run was taken over while the question stood
        answer_the_question(box, "Yes, abort")

    when_the_question_stands(answer)
    window.stop_button.click()
    assert first.cancelled.is_set() and later.cancelled.is_set()  # both the held run and the one that took over are ended
    window._run = first
    assert first.wait(30)  # the run's own thread is over before the test lets go of it, so it leaves nothing behind
    qtbot.waitUntil(lambda: not window.running(), timeout=30000)
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_esc_and_the_cross_on_the_stop_question_never_throw_the_run_away(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 15: Continue processing is the pre-chosen answer, and the answer Esc and the window's cross give
    videos = []
    for name in ("a.mp4", "b.mp4", "c.mp4", "d.mp4"):  # work enough to be left after the first question is answered
        (tmp_path / name).write_bytes(test_videos.plain.read_bytes())
        videos.append(tmp_path / name)
    video = videos[0]
    window = window_with_videos(qtbot, videos)
    qtbot.waitUntil(lambda: all(window._items[str(path)].text(mainwindow.LENGTH) for path in videos), timeout=20000)
    window.parallel_box.setValue(1)
    window.start_button.click()
    run = window._run
    assert run is not None
    seen: list[tuple[str, str]] = []

    def press_escape(box: QMessageBox) -> None:
        default, escape = box.defaultButton(), box.escapeButton()
        assert default is not None and escape is not None
        seen.append((default.text().replace("&", ""), escape.text().replace("&", "")))
        QTest.keyClick(box, Qt.Key.Key_Escape)

    when_the_question_stands(press_escape)
    window.stop_button.click()
    assert seen == [("Continue processing", "Continue processing")]  # both the pre-chosen and the Esc answer
    assert not run.cancelled.is_set() and not run.held  # Esc let the run go on

    def close_the_question(box: QMessageBox) -> None:
        box.close()  # the question's own cross

    assert window.stop_button.isEnabled() and window.running()  # there is still work: the question can be asked again
    when_the_question_stands(close_the_question)
    window.stop_button.click()
    assert not run.cancelled.is_set() and not run.held  # the cross let the run go on too
    qtbot.waitUntil(lambda: not window.running(), timeout=40000)
    assert all((tmp_path / f"{path.name}.jpg").exists() for path in videos)  # the run really went through every video
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_the_four_signs_differ_and_follow_the_window_colours(qtbot: QtBot) -> None:
    # D-018 item 15: each button has its own sign, drawn in the window's own text colour
    window = MainWindow()
    qtbot.addWidget(window)
    movers = (window.top_button, window.up_button, window.down_button, window.bottom_button)

    def drawn(button: QPushButton) -> QImage:
        return button.icon().pixmap(QSize(14, 14)).toImage().convertToFormat(QImage.Format.Format_ARGB32)

    def ink(image: QImage) -> QColor:
        return next(image.pixelColor(x, y) for y in range(image.height()) for x in range(image.width())
                    if image.pixelColor(x, y).alpha() > 200)

    pictures = [drawn(button) for button in movers]
    for one in range(len(pictures)):  # the four signs are four different signs: Top is not Bottom, Up is not Down
        for other in range(one + 1, len(pictures)):
            assert pictures[one] != pictures[other]
    def widest_row(image: QImage) -> int:
        return max(range(14), key=lambda y: sum(1 for x in range(14) if image.pixelColor(x, y).alpha() > 200))

    assert widest_row(pictures[1]) > widest_row(pictures[2])  # Up is wide at its foot, Down at its head: the signs point apart
    top_rows = [y for y in range(14) if any(pictures[0].pixelColor(x, y).alpha() > 200 for x in range(14))]
    bottom_rows = [y for y in range(14) if any(pictures[3].pixelColor(x, y).alpha() > 200 for x in range(14))]
    assert min(top_rows) == 0 and max(bottom_rows) == 13  # Top is drawn against the top edge, Bottom against the bottom
    for button in movers:  # the signs of the buttons that can be used; with an empty list they are off and drawn greyed (1.0.77)
        button.setEnabled(True)
    window.show_move_buttons()
    assert ink(drawn(window.top_button)).rgb() == window.palette().color(QPalette.ColorRole.ButtonText).rgb()
    other = QPalette(window.palette())  # the windows go from light to dark: the signs take the new text colour
    other.setColor(QPalette.ColorRole.ButtonText, QColor("#ff0000"))
    window.setPalette(other)
    assert ink(drawn(window.top_button)).rgb() == QColor("#ff0000").rgb()


def test_the_sort_line_is_off_while_the_file_list_is_empty(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 15 (1.0.77): with no file in the list there is nothing to sort, so Name, Date and the word before them are off
    window = MainWindow()
    qtbot.addWidget(window)
    line = (window.sort_label, window.sort_name_button, window.sort_date_button)
    assert not any(widget.isEnabled() for widget in line)  # an empty list
    (tmp_path / "a.mp4").write_bytes(b"v")
    window.add_videos([tmp_path / "a.mp4"], [])
    assert all(widget.isEnabled() for widget in line)  # a file: there is something to sort
    window.queue_items()[0].setSelected(True)
    window.remove_button.click()
    assert not any(widget.isEnabled() for widget in line)  # empty again
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_a_move_button_that_is_off_shows_its_sign_greyed(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 15 (1.0.77): a button that cannot be used draws its sign in the window's greyed text colour, so it looks off
    window = MainWindow()
    qtbot.addWidget(window)

    def ink(button: QPushButton) -> QColor:
        # a dot right through, never one of the softened edge dots, whose colour the drawing mixed with what lies under it
        image = button.icon().pixmap(QSize(14, 14)).toImage().convertToFormat(QImage.Format.Format_ARGB32)
        return next(image.pixelColor(x, y) for y in range(image.height()) for x in range(image.width())
                    if image.pixelColor(x, y).alpha() == 255)

    movers = (window.top_button, window.up_button, window.down_button, window.bottom_button)
    greyed = QColor("#00aa33")  # a colour no palette gives by itself: it proves the sign reads the window's own greyed button text
    changed = QPalette(window.palette())
    changed.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, greyed)
    window.setPalette(changed)
    assert not any(button.isEnabled() for button in movers)  # an empty list: there is nothing to move
    for button in movers:  # every one of the four, not one of them
        assert ink(button).rgb() == greyed.rgb()
    (tmp_path / "a.mp4").write_bytes(b"v")
    window.add_videos([tmp_path / "a.mp4"], [])
    window.queue_items()[0].setSelected(True)
    on_colour = window.palette().color(QPalette.ColorRole.ButtonText)
    for button in movers:
        assert button.isEnabled()
        assert ink(button).rgb() == on_colour.rgb()
        # the person sees the difference between a button that works and one that does not
        assert ink(button).rgb() != greyed.rgb()
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_a_move_in_a_long_list_keeps_the_moved_rows_in_view(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 15: a move never throws the person back to the top of the list
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    names = [f"video_{number:03}.mp4" for number in range(60)]
    for name in names:
        (tmp_path / name).write_bytes(b"v")
    window.add_videos([tmp_path / name for name in names], [])
    last = window.queue_items()[-1]
    last.setSelected(True)
    window.queue.scrollToItem(last)
    window.up_button.click()
    assert window.queue.visualItemRect(last).intersects(window.queue.viewport().rect())  # the moved row is still in view
    assert window.queue.currentItem() is last
    window.bottom_button.click()
    at_the_bottom = window.queued_paths()
    window.down_button.click()  # a row at the bottom cannot move: the list stays exactly as it is
    assert window.queued_paths() == at_the_bottom
    window.top_button.click()
    assert window.queue.visualItemRect(last).intersects(window.queue.viewport().rect())
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_a_run_that_takes_over_while_the_question_stands_starts_held(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 15: the orphan scan hands over to the videos and the videos to Combine; while the question stands those start held
    video = tmp_path / "a.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    window = window_with_videos(qtbot, [video])
    qtbot.waitUntil(lambda: window._items[str(video)].text(mainwindow.LENGTH) != "", timeout=20000)
    window.start_button.click()
    run = window._run
    assert run is not None
    taken: list[BackgroundRun] = []

    def answer(box: QMessageBox) -> None:
        assert window._asking  # the window knows a question stands
        later = window.taken_over(BackgroundRun([video], lambda path, cancelled, one: None, 1))
        taken.append(later)
        assert later.held  # the run that takes over waits for the answer too
        window._run = later
        answer_the_question(box, "Continue processing")

    when_the_question_stands(answer)
    window.stop_button.click()
    assert not window._asking  # the question is over
    assert taken and not taken[0].held  # Continue processing lets the run that took over go as well
    assert not run.held and not run.cancelled.is_set()
    window._run = run
    qtbot.waitUntil(lambda: not window.running(), timeout=12000)
    assert window.taken_over(BackgroundRun([video], lambda path, cancelled, one: None, 1)).held is False  # no question: it goes
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)


def test_the_escape_key_presses_stop(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 14 and 15: Esc is the key of Stop, so it asks the question and never throws a run away by itself
    video = tmp_path / "a.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    window = window_with_videos(qtbot, [video])
    qtbot.waitUntil(lambda: window._items[str(video)].text(mainwindow.LENGTH) != "", timeout=20000)
    window.show()
    qtbot.waitExposed(window)
    window.start_button.click()
    run = window._run
    assert run is not None
    asked: list[str] = []

    def answer(box: QMessageBox) -> None:
        asked.append(box.text())
        QTest.keyClick(box, Qt.Key.Key_Escape)

    escape = [short for short in window.findChildren(QShortcut) if short.key().toString() == "Esc"]
    assert len(escape) == 1  # Esc is a key of the window
    try:
        when_the_question_stands(answer)
        escape[0].activated.emit()  # the key is pressed: it must reach Stop, which asks before it throws anything away
    finally:
        if asked == []:  # the question never came: the run is ended by hand, so no run is left going
            run.cancel()
    assert asked == ["Are you sure you want to abort the running process?"]
    assert not run.cancelled.is_set()
    qtbot.waitUntil(lambda: not window.running(), timeout=12000)
    qtbot.waitUntil(lambda: not window._length_runs, timeout=10000)


def test_the_sort_buttons_walk_through_up_down_and_off(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 12 (0.0.70): each button goes up, down, off; off gives the order the files were added in
    window = MainWindow()
    qtbot.addWidget(window)
    names = ["c.mp4", "a.mp4", "b.mp4"]
    for name in names:
        (tmp_path / name).write_bytes(b"v")
    for name in names:  # one by one, so the list holds the order they were added in
        window.add_videos([tmp_path / name], [])
    assert [Path(str(path)).name for path in window.queued_paths()] == names
    window.sort_name_button.click()
    assert [Path(str(path)).name for path in window.queued_paths()] == ["a.mp4", "b.mp4", "c.mp4"]
    assert window.sort_name_button.text().endswith("↑") and window.sort_date_button.text().endswith("↕")
    # D-018 item 12 (0.0.72): a sort in use shows as a button that is on, in the window's own selection colour
    assert window.sort_name_button.isChecked() and not window.sort_date_button.isChecked()
    # the four move buttons are off while a sort is on (D-018 item 15)
    assert not any(button.isEnabled() for button in (window.top_button, window.up_button, window.down_button, window.bottom_button))
    window.sort_name_button.click()
    assert [Path(str(path)).name for path in window.queued_paths()] == ["c.mp4", "b.mp4", "a.mp4"]
    assert window.sort_name_button.text().endswith("↓")
    window.sort_name_button.click()
    assert [Path(str(path)).name for path in window.queued_paths()] == names  # off: the order they were added in
    assert window.sort_name_button.text().endswith("↕")
    window.sort_date_button.click()  # the other button takes over, starting at up
    assert window.sort_date_button.text().endswith("↑") and window.sort_name_button.text().endswith("↕")
    assert window.sort_date_button.isChecked() and not window.sort_name_button.isChecked()  # only the sort in use is on
    assert "QPushButton:disabled" in window.sort_date_button.styleSheet()  # a run switches them off, and they must show it
    assert "QPushButton:checked:disabled" in window.sort_date_button.styleSheet()  # the sort in use too, and its text readable

    (tmp_path / "d.mp4").write_bytes(b"v")
    window.add_videos([tmp_path / "d.mp4"], [])
    assert len(window.queued_paths()) == 4  # a file added while a sort is on lands in its place
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_a_switched_off_sort_button_never_keeps_the_lively_colour(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 12 (0.0.72): a sort in use is drawn in the selection colour, and a button switched off during a run is drawn in
    # another colour than the live one, with a text that can be read on it
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    (tmp_path / "a.mp4").write_bytes(b"v")
    window.add_videos([tmp_path / "a.mp4"], [])  # with an empty list the whole sort line is off (1.0.77)
    button = window.sort_name_button
    button.click()  # the sort is in use: the button is on

    def fill() -> str:
        return button.grab().toImage().pixelColor(4, button.height() // 2).name()

    chosen = window.palette().color(QPalette.ColorRole.Highlight)
    live = fill()
    assert live == chosen.name()  # the window's own selection colour, not a shade of it the style made
    button.setEnabled(False)
    assert fill() != live  # during a run it must not look live
    assert _contrast(QColor(fill()), QColor(_text_colour_of(button.styleSheet(), "checked:disabled"))) >= 4.5  # it can be read
    button.setChecked(False)  # no sort: switched off it must still differ from the live button
    assert _text_colour_of(button.styleSheet(), "disabled") != _text_colour_of(button.styleSheet().split("QPushButton:")[0], "")
    live_colours = window.palette().color(QPalette.ColorRole.Highlight)
    other = QPalette(window.palette())
    other.setColor(QPalette.ColorRole.Highlight, QColor("#aa3300"))
    window.setPalette(other)  # a change of light or dark windows must reach the buttons
    assert "#aa3300" in button.styleSheet() and live_colours.name() not in button.styleSheet()
    for colour in ("#000000", "#ffffff", "#808080", "#2a82da", "#ffff00", "#00ff00", "#101010"):
        lively = QColor(colour)
        assert faded(lively).rgb() != lively.rgb()  # whatever colours the window has, something switched off looks different
        assert _contrast(faded(lively), readable_on(faded(lively))) >= 4.5  # and its text can always be read
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def _contrast(one: QColor, other: QColor) -> float:
    """How far apart two colours are to the eye, by the rule the readability standard gives (1 is the same, 21 is black on white)."""
    def brightness(colour: QColor) -> float:
        parts = [part / 255 for part in (colour.red(), colour.green(), colour.blue())]
        straight = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
        return 0.2126 * straight[0] + 0.7152 * straight[1] + 0.0722 * straight[2]

    low, high = sorted((brightness(one), brightness(other)))
    return (high + 0.05) / (low + 0.05)


def _text_colour_of(sheet: str, state: str) -> str:
    """The text colour a style sheet gives a button in this state; with no state, the plain button at the start of the sheet."""
    block = sheet.split(f"QPushButton:{state} {{", 1)[1].split("}", 1)[0] if state else sheet.split("{", 1)[1].split("}", 1)[0]
    after = block.split("; color:")[1] if "; color:" in block else block.split("color:")[1]
    return after.split(";")[0].strip()


def test_the_list_is_written_and_read_back(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018 item 13 (0.0.70): one full path per line, and Import adds them to the list
    window = MainWindow()
    qtbot.addWidget(window)
    for name in ("one.mp4", "two.mp4"):
        (tmp_path / name).write_bytes(b"v")
    window.add_videos([tmp_path / "one.mp4", tmp_path / "two.mp4"], [])
    listing = tmp_path / "videos.txt"
    monkeypatch.setattr(mainwindow, "ask_save_file", lambda *args: str(listing))  # pyrefly: ignore[implicit-any-lambda]
    window.export_list()
    assert listing.read_text(encoding="utf-8").splitlines() == [str(tmp_path / "one.mp4"), str(tmp_path / "two.mp4")]
    window.clear_queue()
    assert window.queued_paths() == []
    monkeypatch.setattr(mainwindow, "ask_open_file", lambda *args: str(listing))  # pyrefly: ignore[implicit-any-lambda]
    window.import_list()
    assert [Path(str(path)).name for path in window.queued_paths()] == ["one.mp4", "two.mp4"]
    window.import_list()  # again: the videos are already there, so nothing is added twice
    assert len(window.queued_paths()) == 2
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_the_keys_of_the_reference_program_work(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path,
                                                monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018 item 14 (0.0.70): Ins, Shift+Ins, Del, Ctrl+Del, Ctrl+Enter, Esc, F2, F3, Ctrl+S
    window = MainWindow()
    qtbot.addWidget(window)
    keys = {shortcut.key().toString(): shortcut for shortcut in window.findChildren(QShortcut)}
    assert set(keys) >= {"Ins", "Shift+Ins", "Del", "Ctrl+Del", "Ctrl+Return", "Esc", "F2", "F3", "Ctrl+S"}
    (tmp_path / "one.mp4").write_bytes(b"v")
    (tmp_path / "two.mp4").write_bytes(b"v")
    window.add_videos([tmp_path / "one.mp4", tmp_path / "two.mp4"], [])
    window.queue_items()[0].setSelected(True)
    keys["Del"].activated.emit()  # Del removes the chosen row
    assert len(window.queued_paths()) == 1
    keys["Ctrl+Del"].activated.emit()  # Ctrl+Del clears the list
    assert window.queued_paths() == []
    asked: list[str] = []
    monkeypatch.setattr(window, "ask_files", lambda: asked.append("files"))
    monkeypatch.setattr(window, "ask_folders", lambda: asked.append("folders"))
    window.add_shortcuts()  # the keys hold the methods, so they are bound again after the patch
    added = {shortcut.key().toString(): shortcut for shortcut in window.findChildren(QShortcut)[len(keys):]}
    added["Ins"].activated.emit()
    added["Shift+Ins"].activated.emit()
    assert asked == ["files", "folders"]
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_a_key_can_never_do_what_its_button_cannot(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 14 (0.0.70): the keys press their own buttons, so nothing happens while that button is off
    window = MainWindow()
    qtbot.addWidget(window)
    keys = {shortcut.key().toString(): shortcut for shortcut in window.findChildren(QShortcut)}
    (tmp_path / "one.mp4").write_bytes(b"v")
    window.add_videos([tmp_path / "one.mp4"], [])
    window.queue_items()[0].setSelected(True)
    window._run = BackgroundRun([tmp_path / "one.mp4"], lambda *args: None, 1)  # as during a run
    window.update_buttons()
    keys["Del"].activated.emit()
    keys["Ctrl+Del"].activated.emit()
    assert len(window.queued_paths()) == 1  # the list is untouched while a run is going
    window._run = None
    window.update_buttons()
    keys["Ctrl+Del"].activated.emit()
    assert window.queued_paths() == []  # and it works again afterwards
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_the_video_extensions_window_ticks_the_extensions(qtbot: QtBot) -> None:
    # D-017 (0.0.68): the button opens a window of tick boxes; none ticked means every extension the program knows
    main = MainWindow()
    qtbot.addWidget(main)
    window = SettingsWindow(main.settings, main, ENVIRONMENT)
    qtbot.addWidget(window)
    button = window.editors["video_extensions"].widget
    assert isinstance(button, QPushButton) and button.text().endswith(f"({len(KNOWN_EXTENSIONS)} of {len(KNOWN_EXTENSIONS)})")
    picker = ExtensionsWindow(".mp4 .mkv", window)
    qtbot.addWidget(picker)
    assert picker.boxes[".mp4"].isChecked() and not picker.boxes[".avi"].isChecked()
    picker.boxes[".avi"].setChecked(True)
    assert picker.text() == ".avi .mkv .mp4"
    for box in picker.boxes.values():
        box.setChecked(False)
    assert chosen_extensions(picker.text()) == frozenset(KNOWN_EXTENSIONS)


def test_load_defaults_puts_the_environment_window_back_after_a_question(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017 (0.0.68): it asks first, and Cancel keeps everything
    main = MainWindow()
    qtbot.addWidget(main)
    settings = main.settings
    settings.program.set("jpeg_quality", 55)
    settings.program.set("sheet_timeout", "600")
    window = SettingsWindow(settings, main, ENVIRONMENT)
    qtbot.addWidget(window)
    Answers(monkeypatch, QMessageBox.StandardButton.No)
    window.load_defaults()
    assert settings.program.whole("jpeg_quality") == 55  # nothing changed
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    window.load_defaults()
    assert settings.program.whole("jpeg_quality") == BY_KEY["jpeg_quality"].default
    assert settings.program.text("sheet_timeout") == BY_KEY["sheet_timeout"].default
    assert load_settings().program.whole("jpeg_quality") == BY_KEY["jpeg_quality"].default  # written at once


def test_an_edit_in_the_sheet_group_and_the_effects_window_is_a_change_of_the_profile(qtbot: QtBot) -> None:
    # D-015: the groups and windows edit the same profile, so Save saves what was changed in them
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    gap = editor.editors["gap_width"].widget
    time_text = editor.editors["time_on"].widget
    assert isinstance(gap, QSpinBox) and isinstance(time_text, QCheckBox)
    assert editor.options.isAncestorOf(gap) and editor.windows["Effects"].isAncestorOf(time_text)
    gap.setValue(9)
    time_text.setChecked(False)
    assert editor.dirty
    editor.save_button.click()
    values = load_profile("A").profile.values
    assert (values["gap_width"], values["time_on"]) == (9, False)


def test_on_a_small_screen_the_profile_window_fits_and_its_groups_scroll(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # G-2: a window larger than the screen would hide Save and Close
    screen_of(monkeypatch, 1366, 500)  # too low for the groups even squeezed to their smallest, with the fonts of Linux and of Windows
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.show()
    qtbot.waitExposed(editor)
    assert editor.width() <= 1366 and editor.height() <= 500
    assert editor.options_scroll.verticalScrollBar().isVisible()


def test_the_old_near_full_screen_size_of_the_profile_window_is_not_used_again(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch,
                                                                                settings_folder_of_the_test: Path) -> None:
    # D-015: the size saved before 0.0.29 is kept in settings.json but not read, so the window opens once at its natural size
    screen_of(monkeypatch, 2560, 1400)
    save_profile(Profile("A"))
    old = Settings()
    old.unknown["editor_window_geometry"] = "AdnQywADAAAAAAAAAAAAAAAACf8AAAWfAAAAAAAAAAAAAAn/AAAFnwAAAAAAAAAACgAAAAAAAAAAAAAACf8AAAWf"
    save_settings(old)
    settings = load_settings()
    editor = ProfileEditor("A", settings)
    qtbot.addWidget(editor)
    editor.show()
    qtbot.waitExposed(editor)
    assert editor.size() == editor.natural_size()
    editor.resize(950, 650)  # above the smallest size of 1.1.83, so it is kept as it is
    editor.close()
    save_settings(settings)
    stored = json.loads((settings_folder_of_the_test / "chrono-thumbnails" / "settings.json").read_text())
    assert stored["editor_window_geometry"] == old.unknown["editor_window_geometry"] and stored["profile_window_geometry"] != ""
    again = ProfileEditor("A", load_settings())  # a saved size comes back
    qtbot.addWidget(again)
    again.show()
    qtbot.waitExposed(again)
    # the height comes back as it was kept; the real test screen is 800 wide, so Qt squeezes the width and the smallest size
    # of 1.1.83 lifts it back to where the groups fit
    assert again.height() == 650 and again.width() == again.minimumSize().width()


def test_a_new_profile_has_the_owners_values_of_the_reference_program() -> None:
    values = Profile("new").values
    program = Settings().program.values  # D-017: the Environment and Settings values belong to the program
    assert (program["remove_video_extension"], program["skip_existing"], values["outline_on"]) == (False, False, True)
    assert (values["first_frame_at_start"], values["last_frame_at_end"]) == (True, True)
    assert (values["simple_columns"], values["simple_rows"], values["simple_tile_width"], values["timeline_flow"]) == (8, 7, 278, "row_by_row")
    assert (values["header_font"], values["header_font_size"], values["header_bold"]) == ("Roboto Mono", 20, True)  # D-020
    assert values["header_template"] == "File Name  : %filename%\nResolution : %resolution%\nDuration   : %duration%"


def test_the_settings_window_holds_every_program_setting_and_saves_it_for_every_profile(qtbot: QtBot, test_videos: VideoSamples) -> None:
    # D-017: the Settings window belongs to the program, the same for every profile
    window = window_with_videos(qtbot, [test_videos.plain, test_videos.rotated[90]])
    assert window.items_label.text() == "Items: 2" and window.items_box.title() == ""
    window.show()
    qtbot.waitExposed(window)
    # since 1.0.76 Items stands on the Progress line, under the list and at its right edge (D-018 item 16)
    label = window.items_label.mapTo(window.items_box, window.items_label.rect().topLeft())
    list_box = window.queue.mapTo(window.items_box, window.queue.rect().bottomRight())
    assert window.items_label.parentWidget() is window.items_box
    assert label.y() >= list_box.y()  # under the list
    assert abs(label.x() + window.items_label.width() - list_box.x()) <= 4  # at the list's right edge
    assert window.done_label.mapTo(window.items_box, window.done_label.rect().topLeft()).x() < label.x()
    settings = SettingsWindow(window.settings, window)
    assert set(settings.editors) == {spec.key for spec in PROGRAM_FIELDS if spec.shown and spec.tab == "Settings"}  # only its own ten
    skip = settings.editors["skip_existing"].widget
    assert isinstance(skip, QCheckBox) and not skip.isChecked()
    skip.setChecked(True)
    assert load_settings().program.flag("skip_existing")
    assert "skip_existing" not in load_profile("fast").profile.values
    settings.close()
    lengths_read(qtbot, window)


def test_profiles_environment_and_settings_open_their_windows_and_the_add_row_is_below_the_list(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []

    def run_editor(editor: ProfileEditor) -> int:
        opened.append("Profiles")
        return 0

    def run_settings(settings: SettingsWindow) -> int:
        opened.append(settings.windowTitle())
        return 0

    monkeypatch.setattr(ProfileEditor, "exec", run_editor)
    monkeypatch.setattr(SettingsWindow, "exec", run_settings)
    window = window_with_videos(qtbot, [])
    window.show()
    assert [button.text() for button in (window.profiles_button, window.environment_button, window.settings_button)] == ["Profiles", "Environment", "Settings"]
    window.profiles_button.click()
    window.environment_button.click()
    window.settings_button.click()
    assert opened == ["Profiles", "Environment", "Settings"]
    add_row_top = window.add_folders_button.mapTo(window, window.add_folders_button.rect().topLeft()).y()
    done_top = window.progress.mapTo(window, window.progress.rect().topLeft()).y()
    assert window.queue.mapTo(window, window.queue.rect().bottomLeft()).y() < done_top < add_row_top
    for width in (900, 1400):  # the progress is exactly as wide as the list above it, at any window width
        window.resize(width, 600)
        QApplication.processEvents()
        bar = (window.progress.mapTo(window, window.progress.rect().topLeft()).x(), window.progress.mapTo(window, window.progress.rect().topRight()).x())
        items = (window.queue.mapTo(window, window.queue.rect().topLeft()).x(), window.queue.mapTo(window, window.queue.rect().topRight()).x())
        assert bar == items  # the bar's own edges, not those of a box around it
    assert window.progress.alignment() & Qt.AlignmentFlag.AlignHCenter  # Windows draws text that is not centred beside a shorter bar
    assert keeps_its_text_colour(window.progress)
    editor = ProfileEditor("fast", Settings())
    qtbot.addWidget(editor)
    assert "Environment" not in editor.windows  # D-017: each button opens only its own window
    environment = SettingsWindow(Settings(), editor, "Environment")
    assert set(environment.editors) == {spec.key for spec in FIELDS if spec.tab == "Environment" and spec.shown}
    assert not set(environment.editors) & set(Profile("x").values)  # a profile holds none of them
    environment.close()


def test_the_settings_window_clears_its_message_after_a_good_save(qtbot: QtBot) -> None:
    settings = Settings()
    settings.problems.append("Settings: JPEG quality had an unusable value; it is back at its default")
    parent = QWidget()
    qtbot.addWidget(parent)
    window = SettingsWindow(settings, parent)
    assert window.problem.text().startswith("Settings: JPEG quality")
    skip = window.editors["skip_existing"].widget
    assert isinstance(skip, QCheckBox)
    skip.setChecked(True)
    assert window.problem.text() == "" and settings.problems == []  # reopening the window shows no repaired problem
    assert load_settings().program.flag("skip_existing") and load_settings().problems == []
    window.close()


def click_cell(window: MainWindow, row: int, column: int) -> None:
    item = window.queue.topLevelItem(row)
    assert item is not None
    rect = window.queue.visualItemRect(item)
    x = window.queue.header().sectionViewportPosition(column) + window.queue.columnWidth(column) // 2
    QTest.mouseClick(window.queue.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(x, rect.center().y()))


def test_the_item_list_shows_mark_length_full_path_size_and_a_remove_mark(qtbot: QtBot, test_videos: VideoSamples) -> None:
    window = window_with_videos(qtbot, [test_videos.plain])
    item = window.queue.topLevelItem(0)
    assert item is not None and not window.queue.isHeaderHidden()
    header = window.queue.headerItem()
    assert [header.text(column) for column in range(window.queue.columnCount())] == ["", "Length", "File", "Size", ""]
    center = Qt.AlignmentFlag.AlignCenter.value
    assert all(source.textAlignment(column) == center for source in (item, header) for column in (mainwindow.LENGTH, mainwindow.SIZE))
    qtbot.waitUntil(lambda: item.text(mainwindow.LENGTH) != "", timeout=10000)
    assert item.text(mainwindow.LENGTH) == "00:00:03"
    assert item.text(mainwindow.FILE) == str(test_videos.plain)
    assert item.text(mainwindow.SIZE) == mainwindow.size_text(test_videos.plain.stat().st_size)
    assert (item.text(mainwindow.MARK), item.text(mainwindow.REMOVE)) == ("", mainwindow.REMOVE_MARK)
    assert window.clear_button.text() == "Clear All"
    window.show()  # the buttons have their places only once the window is laid out
    qtbot.waitExposed(window)
    clear_completed_top = window.clear_completed_button.mapTo(window, window.clear_completed_button.rect().topLeft()).y()
    assert window.clear_button.mapTo(window, window.clear_button.rect().topLeft()).y() > clear_completed_top  # D-018: Clear All at the bottom
    assert window.remove_button.nextInFocusChain() is window.clear_completed_button  # Tab goes down the column
    assert window.clear_completed_button.nextInFocusChain() is window.clear_button
    assert not window.clear_completed_button.isHidden() and not window.clear_completed_button.isEnabled()


def test_the_size_cell_shows_ready_then_the_frames_then_the_size_again(qtbot: QtBot, tmp_path: Path, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)  # a failing test may close the window during its run: the question is answered
    release = threading.Event()

    def slow_sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event,
                   progress: Callable[[Path, int, int], None] | None = None, run_started: object = None, web_folder: str = "") -> SheetResult:
        if progress is not None:
            progress(video, 1, 4)
        release.wait(10)
        return SheetResult(video.with_name(video.name + ".jpg"), False)

    monkeypatch.setattr(mainwindow, "make_sheet", slow_sheet)
    videos = []
    for name in ("a.mp4", "b.mp4"):
        videos.append(tmp_path / name)
        videos[-1].write_bytes(test_videos.plain.read_bytes())
    window = window_with_videos(qtbot, videos)
    window.show()
    qtbot.waitExposed(window)
    window.parallel_box.setValue(1)
    window.start_button.click()
    first, second = window._items[str(videos[0])], window._items[str(videos[1])]

    def first_shows_its_frames() -> bool:
        bar = window.queue.itemWidget(first, mainwindow.SIZE)
        # D-018: the bar fills the cell with its text on it; Windows puts text that is not centred beside a shorter bar
        return (isinstance(bar, QProgressBar) and bar.text() == "1 of 4 frames, 25%"
                and bool(bar.alignment() & Qt.AlignmentFlag.AlignHCenter) and keeps_its_text_colour(bar))

    try:
        qtbot.waitUntil(first_shows_its_frames, timeout=5000)
        QApplication.processEvents()
        assert window.queue.visualItemRect(first).height() == window.queue.visualItemRect(second).height() > 0
        assert second.text(mainwindow.SIZE) == mainwindow.READY
    finally:
        release.set()
    qtbot.waitUntil(lambda: not window.running(), timeout=10000)
    for item in (first, second):
        assert window.queue.itemWidget(item, mainwindow.SIZE) is None
        assert (item.text(mainwindow.MARK), item.text(mainwindow.SIZE)) == (mainwindow.DONE_MARK, item.data(mainwindow.SIZE, mainwindow.SIZE_ROLE))


def test_the_remove_mark_removes_its_row_but_not_during_a_run(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)  # a failing test may close the window during its run: the question is answered
    release = threading.Event()

    def held_sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
        release.wait(10)
        return SheetResult(video.with_name(video.name + ".jpg"), False)

    monkeypatch.setattr(mainwindow, "make_sheet", held_sheet)
    videos = []
    for name in ("a.mp4", "b.mp4", "c.mp4"):
        videos.append(tmp_path / name)
        videos[-1].write_bytes(b"")
    window = window_with_videos(qtbot, videos)
    window.show()
    qtbot.waitExposed(window)
    click_cell(window, 1, mainwindow.REMOVE)
    assert window.queued_paths() == [videos[0], videos[2]]
    click_cell(window, 0, mainwindow.MARK)  # only the remove mark removes
    assert window.queued_paths() == [videos[0], videos[2]]
    window.start_button.click()
    try:
        click_cell(window, 0, mainwindow.REMOVE)
        assert window.queued_paths() == [videos[0], videos[2]]
    finally:
        release.set()
    qtbot.waitUntil(lambda: not window.running(), timeout=10000)


def test_clear_completed_removes_only_finished_rows_and_start_makes_every_row_again(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)  # a failing test may close the window during its run: the question is answered
    made: list[str] = []

    def sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
        made.append(video.name)
        if video.name == "bad.mp4":
            raise ValueError("unreadable")
        return SheetResult(video.with_name(video.name + ".jpg"), False)

    monkeypatch.setattr(mainwindow, "make_sheet", sheet)
    videos = []
    for name in ("good.mp4", "bad.mp4"):
        videos.append(tmp_path / name)
        videos[-1].write_bytes(b"")
    window = window_with_videos(qtbot, videos)
    window.show()
    qtbot.waitExposed(window)
    bar_width = window.clear_button.width()
    window.start_button.click()
    qtbot.waitUntil(lambda: not window.running(), timeout=10000)
    QApplication.processEvents()
    assert window.clear_completed_button.isEnabled() and window.start_button.isEnabled()
    assert window.clear_button.width() == bar_width  # the button bar is as wide from the start as after the first finished video
    window.start_button.click()  # D-018: every row is made again, the finished one too
    qtbot.waitUntil(lambda: not window.running(), timeout=10000)
    assert sorted(made) == ["bad.mp4", "bad.mp4", "good.mp4", "good.mp4"]
    window.clear_completed_button.click()
    assert window.queued_paths() == [videos[1]] and not window.clear_completed_button.isEnabled()


def test_start_can_run_a_list_again_when_every_row_is_finished(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018: after a profile change the same list is made again; "Progress" names the bar
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)  # a failing test may close the window during its run: the question is answered
    made: list[str] = []

    def sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
        made.append(video.name)
        return SheetResult(video.with_name(video.name + ".jpg"), False)

    monkeypatch.setattr(mainwindow, "make_sheet", sheet)
    video = tmp_path / "good.mp4"
    video.write_bytes(b"")
    window = window_with_videos(qtbot, [video])
    assert window.done_label.text() == "Progress"
    window.start_button.click()
    qtbot.waitUntil(lambda: not window.running(), timeout=10000)
    assert window.queue_items()[0].text(mainwindow.MARK) == mainwindow.DONE_MARK and window.start_button.isEnabled()
    window.start_button.click()
    qtbot.waitUntil(lambda: not window.running(), timeout=10000)
    assert made == ["good.mp4", "good.mp4"] and window.queue_items()[0].text(mainwindow.MARK) == mainwindow.DONE_MARK


def test_the_list_follows_the_work_during_a_run(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018: each video that starts comes into view, so the rows being worked on are always visible
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)  # a failing test may close the window during its run: the question is answered

    def sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
        return SheetResult(video.with_name(video.name + ".jpg"), False)

    monkeypatch.setattr(mainwindow, "make_sheet", sheet)
    videos = []
    for number in range(40):
        videos.append(tmp_path / f"v{number:02d}.mp4")
        videos[-1].write_bytes(b"")
    window = window_with_videos(qtbot, videos)
    window.resize(900, 500)
    window.show()
    qtbot.waitExposed(window)
    last = window.queue_items()[-1]
    assert window.queue.visualItemRect(last).top() >= window.queue.viewport().height()  # out of sight before the run
    window.video_started(str(videos[-1]))
    rect = window.queue.visualItemRect(last)
    assert 0 <= rect.top() and rect.bottom() <= window.queue.viewport().height()
    first = window.queue_items()[0]
    window.video_started(str(videos[0]))
    rect = window.queue.visualItemRect(first)
    assert 0 <= rect.top() and rect.bottom() <= window.queue.viewport().height()


def test_no_row_is_selected_during_a_run(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018: a selection is of no use during a run and would hide a row's progress; after the run selecting works again
    Answers(monkeypatch, QMessageBox.StandardButton.Yes)  # a failing test may close the window during its run: the question is answered
    release = threading.Event()

    def sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: object = None,
                   run_started: object = None, web_folder: str = "") -> SheetResult:
        release.wait(10)
        return SheetResult(video.with_name(video.name + ".jpg"), False)

    monkeypatch.setattr(mainwindow, "make_sheet", sheet)
    videos = []
    for name in ("a.mp4", "b.mp4"):
        videos.append(tmp_path / name)
        videos[-1].write_bytes(b"")
    window = window_with_videos(qtbot, videos)
    window.show()
    qtbot.waitExposed(window)
    window.queue.setCurrentItem(window.queue_items()[1])
    assert window.queue.selectedItems()
    try:
        window.queue.setFocus()
        window.start_button.click()
        assert window.running() and not window.queue.selectedItems() and window.queue.currentItem() is None
        click_cell(window, 0, mainwindow.FILE)
        assert not window.queue.selectedItems() and not window.queue.hasFocus()  # no frame: the list has no keyboard focus
    finally:
        release.set()
    qtbot.waitUntil(lambda: not window.running(), timeout=10000)
    click_cell(window, 0, mainwindow.FILE)
    assert window.queue.selectedItems() == [window.queue_items()[0]]


def column_widths(window: MainWindow) -> list[int]:
    return [window.queue.columnWidth(column) for column in range(window.queue.columnCount())]


def test_the_columns_fill_the_list_exactly_at_any_width_and_after_any_drag(qtbot: QtBot, tmp_path: Path) -> None:
    video = tmp_path / "a.mp4"
    video.write_bytes(b"")
    window = window_with_videos(qtbot, [video])
    window.show()
    qtbot.waitExposed(window)
    assert window.queue.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    for width in (900, 1400, 700):
        window.resize(width, 600)
        QApplication.processEvents()
        assert sum(column_widths(window)) == window.queue.viewport().width()
    header = window.queue.header()
    before = column_widths(window)
    header.resizeSection(mainwindow.LENGTH, before[mainwindow.LENGTH] + 50)  # a drag of the edge right of Length
    after = column_widths(window)
    assert after[mainwindow.FILE] == before[mainwindow.FILE] - 50 and sum(after) == window.queue.viewport().width()
    header.resizeSection(mainwindow.FILE, after[mainwindow.FILE] + 30)  # a drag of the edge between File and Size
    moved = column_widths(window)
    assert (moved[mainwindow.FILE], moved[mainwindow.SIZE]) == (after[mainwindow.FILE] + 30, after[mainwindow.SIZE] - 30)
    header.resizeSection(mainwindow.SIZE, 5000)  # wider than the list: it stops where File has no room left
    assert sum(column_widths(window)) == window.queue.viewport().width()
    assert window.queue.columnWidth(mainwindow.FILE) == header.minimumSectionSize()


def test_the_column_widths_are_saved_and_come_back(qtbot: QtBot, tmp_path: Path) -> None:
    video = tmp_path / "a.mp4"
    video.write_bytes(b"")
    window = window_with_videos(qtbot, [video])
    window.show()
    qtbot.waitExposed(window)
    window.queue.header().resizeSection(mainwindow.SIZE, 230)
    window.queue.header().resizeSection(mainwindow.LENGTH, 140)
    window.close()
    assert load_settings().item_columns[mainwindow.LENGTH] == 140 and load_settings().item_columns[mainwindow.SIZE] == 230
    again = MainWindow()
    qtbot.addWidget(again)
    assert (again.queue.columnWidth(mainwindow.LENGTH), again.queue.columnWidth(mainwindow.SIZE)) == (140, 230)


def test_the_header_text_box_is_three_lines_high_and_the_window_is_shorter_for_it(qtbot: QtBot,
                                                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    # D-020 (1.1.80): the owner's design; the box holds three lines, so everything under it and the window itself move up
    screen_of(monkeypatch, 1920, 1040)
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.resize(editor.natural_size())
    editor.show()
    QApplication.processEvents()
    box = editor.editors["header_template"].widget.findChildren(QPlainTextEdit)[0]
    assert optionwindows.TEMPLATE_LINES == 3
    assert box.height() == box.minimumHeight()  # it takes the room it asks for, not the room a text box asks for by itself
    bar = box.verticalScrollBar()
    box.setPlainText("one\ntwo\nthree")
    QApplication.processEvents()
    assert not bar.isVisible() and bar.maximum() == 0  # three lines stand in it without a bar
    box.setPlainText("one\ntwo\nthree\nfour")
    QApplication.processEvents()
    assert bar.maximum() > 0  # a fourth line scrolls, as any longer header does
    # the same window with six lines has a taller box, and is taller for it
    monkeypatch.setattr(optionwindows, "TEMPLATE_LINES", 6)
    taller = ProfileEditor("A", Settings())
    qtbot.addWidget(taller)
    taller.show()
    QApplication.processEvents()
    tall_box = taller.editors["header_template"].widget.findChildren(QPlainTextEdit)[0]
    paper = box.document()
    line = paper.documentLayout().blockBoundingRect(paper.firstBlock()).height()  # as the box lays a line out, not the font
    assert tall_box.minimumHeight() - box.minimumHeight() == 3 * line  # exactly three lines more
    assert taller.natural_size().height() > editor.natural_size().height()


@pytest.mark.parametrize("points", [8, 10, 12, 14, 16])
def test_the_header_text_box_holds_its_lines_at_every_font_size(qtbot: QtBot, points: int) -> None:
    # D-020 (1.1.80): a box measured from the font scrolls at some sizes; this one holds its lines at all of them
    font = QFont(optionwindows.EDITING_FONT)
    font.setPointSize(points)
    box = QPlainTextEdit()
    qtbot.addWidget(box)
    box.setFont(font)
    box.setMinimumHeight(optionwindows.room_for_lines(box, optionwindows.TEMPLATE_LINES))
    box.resize(400, box.minimumHeight())
    box.show()
    QApplication.processEvents()
    bar = box.verticalScrollBar()
    box.setPlainText("\n".join(f"line {number}" for number in range(optionwindows.TEMPLATE_LINES)))
    QApplication.processEvents()
    assert bar.maximum() == 0  # the lines it promises stand in it without a bar
    box.setPlainText("\n".join(f"line {number}" for number in range(optionwindows.TEMPLATE_LINES + 1)))
    QApplication.processEvents()
    assert bar.maximum() > 0  # and one line more scrolls, so the box is no taller than it must be


def test_a_profile_window_kept_by_an_older_version_opens_at_its_own_size(qtbot: QtBot,
                                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    # D-015 (1.1.80): the arrangement changed, so a size kept for the older one is not used; it is kept again from now on
    assert profileeditor.WINDOW_LAYOUT == 5  # raised for Preview in the button column and the status line beside OK
    screen_of(monkeypatch, 1920, 1040)
    save_profile(Profile("A"))
    settings = Settings()
    first = ProfileEditor("A", settings)
    qtbot.addWidget(first)
    first.show()
    QApplication.processEvents()
    first.resize(first.width() + 200, first.height() + 150)  # a size of the person's own
    QApplication.processEvents()
    kept = first.height()  # the height is what this arrangement changed; the offscreen screen does not keep a width
    first.close()  # closing keeps that size, under this arrangement's number
    assert settings.profile_window_layout == profileeditor.WINDOW_LAYOUT and settings.profile_window_geometry
    again = ProfileEditor("A", settings)
    qtbot.addWidget(again)
    again.show()
    QApplication.processEvents()
    assert again.height() == kept  # the same arrangement: the size comes back
    again.close()
    settings.profile_window_layout = profileeditor.WINDOW_LAYOUT - 1  # as a size kept by 1.1.79 stands in the settings
    older = ProfileEditor("A", settings)
    qtbot.addWidget(older)
    older.show()
    QApplication.processEvents()
    assert older.height() != kept  # a size of another arrangement is left alone
    assert older.height() <= older.natural_size().height()  # it opens at its own size instead
