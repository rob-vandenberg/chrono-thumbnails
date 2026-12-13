"""Every window remembers its size and place under a fixed key and opens centred on the main window the first time; every dialog box
has a fixed size, no maximize button, and opens centred on the main window (D-034, APPLICATION-REQUIREMENTS 2.2 and 2.4)."""
import threading
from collections.abc import Callable
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QScreen
from PySide6.QtWidgets import QColorDialog, QDialog, QFileDialog, QFontDialog, QInputDialog, QPushButton, QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.config.profile import Profile, save_profile
from chrono_thumbnails.config.settings import load_settings
from chrono_thumbnails.ui import leaving, ownwindows, settingswindow
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.optionwindows import ExtensionsWindow
from chrono_thumbnails.ui.runner import BackgroundRun
from chrono_thumbnails.ui.settingswindow import PreviewDialog, SettingsWindow
from chrono_thumbnails.ui.sketchpane import LEAST_WIDTH
from chrono_thumbnails.ui.sheetjob import make_sheet_image
from chrono_thumbnails.ui.updatewindows import UpdateWindow
from chrono_thumbnails.ui.windowplace import place_text, stored_place
from tests.conftest import VideoSamples
from tests.ui.test_ui_general import FOUND
from tests.ui.test_ui_sheetfiles import fast_profile, video_in
from tests.ui.test_ui_windows import Chooses

# --- Version ------------------------------------------------------------
__version__ = "test_ui_windowplace.py 3.1.149"

# --- Version history ----------------------------------------------------
# v3.1.149: The factory reset warning is made by ownwindows.choose (D-037)
# v3.1.146: Cancel with changes answers Discard (D-037)
# v3.0.145: Settings reopens as wide as it was first closed, the pane at its least width (Q256)
# v3.0.144: Every test has a screen of 1600 x 1000, wider than the main window in every language
# v3.0.135: The Settings window also keeps the width it gives the pane, under its own fixed key (the owner)
# v3.0.130: Initial (D-034)

MAIN_PLACE = QPoint(0, 0)
SCREEN = QRect(0, 0, 1600, 1000)  # the offscreen screen is only 800 x 800, narrower than the main window in Dutch (1036)
MOVED = QPoint(30, 40)
RESIZED = QSize(640, 520)
NEAR = 3  # pixels: the offscreen test screen draws a thin frame around a window


@pytest.fixture(autouse=True)
def real_size_screen(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here has a screen as large as a real one, so the main window stands on it whole in every language."""
    def available(screen: QScreen) -> QRect:
        return QRect(SCREEN)

    monkeypatch.setattr(QScreen, "availableGeometry", available)


def assert_centred_on(place: QWidget | QRect, main: QWidget) -> None:
    middle = place.frameGeometry().center() if isinstance(place, QWidget) else place.center()
    difference = middle - main.frameGeometry().center()
    assert abs(difference.x()) <= NEAR and abs(difference.y()) <= NEAR, (middle, main.frameGeometry().center())


def main_window(qtbot: QtBot) -> MainWindow:
    window = MainWindow()
    qtbot.addWidget(window)
    window.resize(500, 700)  # Qt keeps it at its least width
    window.move(MAIN_PLACE)
    window.show()
    qtbot.waitExposed(window)
    return window


def settings_window(qtbot: QtBot, main: MainWindow) -> SettingsWindow:
    """The Settings window as the main window opens it, moved away from the main window's centre."""
    save_profile(Profile("A"))
    window = SettingsWindow("A", main.settings, main)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    qtbot.wait(20)
    window.move(10, 10)
    return window


class Cycle:
    """Takes the place of exec(): shows the window as exec() would, notes where it opened, moves and resizes it the first time as a
    person would, and closes it with Cancel."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, kind: type[QDialog]) -> None:
        self.opened: list[QRect] = []
        self.dialogs: list[QDialog] = []

        def instead(dialog: QDialog) -> int:
            dialog.show()
            self.dialogs.append(dialog)
            self.opened.append(QRect(dialog.pos(), dialog.size()))
            if len(self.opened) == 1:
                dialog.move(MOVED)
                dialog.resize(RESIZED)
            dialog.reject()
            return int(QDialog.DialogCode.Rejected.value)

        monkeypatch.setattr(kind, "exec", instead)


def _image_button(window: SettingsWindow) -> QPushButton:
    window.field_changed("background_image_on", True)  # the picture's button works only with it on
    button = [one for one in window.editors["background_image"].widget.findChildren(QPushButton)][0]
    assert button.isEnabled()
    return button


def _font_button(window: SettingsWindow) -> QPushButton:
    return [one for one in window.editors["header_font"].widget.findChildren(QPushButton)][0]


# key, kind of window, and how the program opens it: from the main window, or from the Settings window
OPENERS: list[tuple[str, type[QDialog], Callable[[MainWindow, Callable[[], SettingsWindow]], None]]] = [
    ("add_videos", QFileDialog, lambda main, settings: main.ask_files()),
    ("add_folder", QFileDialog, lambda main, settings: main.ask_folders()),
    ("import_list", QFileDialog, lambda main, settings: main.import_list()),
    ("export_list", QFileDialog, lambda main, settings: main.export_list()),
    ("add_url", QInputDialog, lambda main, settings: main.ask_urls()),
    ("import_profile", QFileDialog, lambda main, settings: settings().import_file()),
    ("export_profile", QFileDialog, lambda main, settings: settings().export_file()),
    ("preview_video", QFileDialog, lambda main, settings: settings().ask_preview()),
    ("choose_image", QFileDialog, lambda main, settings: _image_button(settings()).click()),
    ("choose_font", QFontDialog, lambda main, settings: _font_button(settings()).click()),
]


@pytest.mark.parametrize(("key", "kind", "opener"), OPENERS, ids=[key for key, _, _ in OPENERS])
def test_a_window_opens_centred_the_first_time_and_then_where_it_was_left(
        qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, key: str, kind: type[QDialog],
        opener: Callable[[MainWindow, Callable[[], SettingsWindow]], None]) -> None:
    # D-034, the owner's screenshot of 2.0.125: the file window did not remember its place; 2.2 items 2 and 4
    Chooses(monkeypatch, "discard")  # Cancel and the end of the test throw the changes away (D-037)
    main = main_window(qtbot)
    held: list[SettingsWindow] = []

    def settings() -> SettingsWindow:
        if not held:
            held.append(settings_window(qtbot, main))
        return held[0]

    cycle = Cycle(monkeypatch, kind)
    opener(main, settings)
    assert len(cycle.dialogs) == 1
    assert_centred_on(cycle.opened[0], main)  # on the main window, not on the Settings window it may hang from
    assert key in main.settings.window_places and key in load_settings().window_places  # its own key, written at once
    opener(main, settings)
    assert len(cycle.opened) == 2
    assert cycle.opened[1] == QRect(MOVED, RESIZED)  # the same size and place as it was left


def test_a_place_never_writes_settings_that_were_not_applied(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # a reviewer of 3.0.130: a file window opened from Settings while a change there is not applied yet
    Chooses(monkeypatch, "discard")  # Cancel and the end of the test throw the changes away (D-037)
    main = main_window(qtbot)
    parent = settings_window(qtbot, main)
    main.settings.program.values["update_check"] = "off"  # shown in the Settings window, not applied
    cycle = Cycle(monkeypatch, QFileDialog)
    parent.import_file()
    assert len(cycle.dialogs) == 1
    on_disk = load_settings()
    assert "import_profile" in on_disk.window_places and on_disk.program.values["update_check"] != "off"


def test_each_window_keeps_its_own_place(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-034: Add videos and Import a list are both file windows, yet each opens where it was left
    main = main_window(qtbot)
    cycle = Cycle(monkeypatch, QFileDialog)
    main.ask_files()
    main.import_list()
    assert_centred_on(cycle.opened[1], main)  # its first time, though Add videos was moved


def test_a_place_on_no_screen_opens_centred_on_the_main_window(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.2 item 4: a screen that is gone leaves no window out of reach
    main = main_window(qtbot)
    main.settings.window_places["add_videos"] = "5000,5000,640,520"
    cycle = Cycle(monkeypatch, QFileDialog)
    main.ask_files()
    assert_centred_on(cycle.opened[0], main)


def test_a_place_whose_title_bar_is_on_no_screen_opens_centred(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # a reviewer of 3.0.130: a window left near the edge of a monitor that is gone must not come back as a sliver out of reach
    main = main_window(qtbot)
    main.settings.window_places["add_videos"] = "1500,100,640,520"  # its left edge on the screen, the middle of its title bar not
    cycle = Cycle(monkeypatch, QFileDialog)
    main.ask_files()
    assert_centred_on(cycle.opened[0], main)


def test_a_place_larger_than_the_screen_opens_as_large_as_the_screen(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # left large on a big monitor, opened on a smaller one
    main = main_window(qtbot)
    main.settings.window_places["add_videos"] = "0,0,3000,2000"
    cycle = Cycle(monkeypatch, QFileDialog)
    main.ask_files()
    room = main.screen().availableGeometry()
    assert cycle.opened[0].width() <= room.width() and cycle.opened[0].height() <= room.height()


def test_a_place_partly_past_the_screen_edge_is_moved_onto_it(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # a reviewer of 3.0.130: its title bar on the screen, its bottom with the buttons below the screen's edge (2.2 item 4)
    main = main_window(qtbot)
    main.settings.window_places["add_videos"] = "100,500,640,520"
    cycle = Cycle(monkeypatch, QFileDialog)
    main.ask_files()
    room = main.screen().availableGeometry()
    assert room.contains(cycle.opened[0]) and cycle.opened[0].size() == QSize(640, 520)


def test_a_damaged_place_is_no_place() -> None:
    # OR-4: settings.json is a file a person can edit
    assert stored_place("") is None and stored_place("1,2,3") is None and stored_place("a,b,c,d") is None
    assert stored_place("1,2,0,5") is None and stored_place("1,2,3,4,wide") is None
    found = stored_place("1,2,300,400")
    assert found is not None and found[0] == QRect(1, 2, 300, 400) and not found[1]


def test_the_place_is_kept_as_at_full_size(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-031: the size is kept as at 100 %, so a window keeps its size when the UI scaling changes between two openings
    window = QWidget()
    qtbot.addWidget(window)
    window.resize(300, 200)
    window.move(10, 20)
    window.show()
    qtbot.waitExposed(window)
    monkeypatch.setattr("chrono_thumbnails.ui.windowplace.program_scale", lambda: 150)
    kept = place_text(window)
    assert kept.split(",")[2:] == ["200", "133"]
    found = stored_place(kept)
    assert found is not None and found[0].size() == QSize(300, 200)  # back at 150 %, give or take the rounding
    assert found[0].topLeft() == window.pos()  # the frame's corner, as move() takes it


def test_the_preview_opens_centred_the_first_time_and_then_where_it_was_left(qtbot: QtBot, test_videos: VideoSamples,
                                                                              tmp_path: Path) -> None:
    # D-034 item 5: the real sheet's window, instead of opening at its computed size every time
    main = main_window(qtbot)
    parent = settings_window(qtbot, main)
    sheet = make_sheet_image(video_in(tmp_path, test_videos), fast_profile(grid_mode="simple", simple_columns=2, simple_rows=1,
                                                                           simple_tile_width=16), threading.Event())
    first = PreviewDialog(sheet, "clip.mp4", parent)
    first.show()
    qtbot.waitExposed(first)
    assert_centred_on(first, main)
    first.move(MOVED)
    first.resize(RESIZED)
    first.close()
    again = PreviewDialog(sheet, "clip.mp4", parent)
    again.show()
    qtbot.waitExposed(again)
    assert QRect(again.pos(), again.size()) == QRect(MOVED, RESIZED)
    again.close()
    assert settingswindow.PREVIEW_PLACE in load_settings().window_places


def test_the_settings_window_keeps_its_place_under_a_fixed_key(qtbot: QtBot) -> None:
    # D-034 item 6: never the title, which changes with the language; the place 2.0.125 kept under "Settings" is read once
    main = main_window(qtbot)
    old = settings_window(qtbot, main)
    old.resize(old.width(), 650)
    qtbot.wait(20)
    size = old.size()
    old.cancel_button.click()
    places = load_settings().window_places
    assert settingswindow.PLACE in places and settingswindow.OLD_PLACE not in places
    main.settings.window_places = {settingswindow.OLD_PLACE: places[settingswindow.PLACE]}  # as 2.0.125 left it
    again = SettingsWindow("A", main.settings, main)
    qtbot.addWidget(again)
    again.show()
    qtbot.waitExposed(again)
    qtbot.wait(20)
    assert again.size() == size  # the old key's place, read
    again.cancel_button.click()
    assert set(main.settings.window_places) == {settingswindow.PLACE, settingswindow.PANE_PLACE}  # from now on under the fixed keys alone


def test_settings_reopens_as_wide_as_it_was_first_closed_with_the_pane_at_its_least_width(qtbot: QtBot) -> None:
    # Q256, the owner: the first opening gives the pane its least width; it opened again at its own 320, the window 92 wider
    main = main_window(qtbot)
    first = settings_window(qtbot, main)
    assert first.pane.isVisible() and first.pane.width() == LEAST_WIDTH and main.settings.sketch_width == 0
    width = first.width()
    first.cancel_button.click()
    again = SettingsWindow("A", main.settings, main)
    qtbot.addWidget(again)
    again.show()
    qtbot.waitExposed(again)
    qtbot.wait(20)
    assert (again.width(), again.pane.width()) == (width, LEAST_WIDTH)
    again.cancel_button.click()


def assert_dialog_box(dialog: QDialog, main: QWidget) -> None:
    assert dialog.minimumSize() == dialog.maximumSize() == dialog.size()  # it cannot be resized
    assert not dialog.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint
    assert not dialog.windowFlags() & Qt.WindowType.WindowMinimizeButtonHint
    assert_centred_on(dialog, main)


OWN_CHOOSE = ownwindows._choose  # noqa: SLF001 - taken before a test puts its own answer in its place


def answer_on_show(monkeypatch: pytest.MonkeyPatch, kind: type[QDialog], main: QWidget, checked: list[bool]) -> None:
    """Takes the place of exec(): shows the dialog box, checks it, and closes it."""

    def instead(dialog: QDialog) -> int:
        dialog.show()
        try:
            assert_dialog_box(dialog, main)
            checked.append(True)
        finally:
            dialog.reject()
        return int(QDialog.DialogCode.Rejected.value)

    monkeypatch.setattr(kind, "exec", instead)


def test_the_video_extensions_window_is_a_dialog_box(qtbot: QtBot) -> None:
    # D-034 item 7, Q242
    main = main_window(qtbot)
    window = ExtensionsWindow("", main)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    assert_dialog_box(window, main)


def test_the_update_window_is_a_dialog_box(qtbot: QtBot) -> None:
    # D-034 item 7, Q243
    main = main_window(qtbot)
    window = UpdateWindow(FOUND, None, main)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    assert_dialog_box(window, main)


def test_the_colour_window_is_a_dialog_box(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    main = main_window(qtbot)
    checked: list[bool] = []
    answer_on_show(monkeypatch, QColorDialog, main, checked)
    ownwindows.ask_colour(main, QColor("#ff0000"))
    assert checked == [True]


def test_new_and_rename_profile_are_dialog_boxes(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    main = main_window(qtbot)
    checked: list[bool] = []
    answer_on_show(monkeypatch, QInputDialog, main, checked)
    ownwindows.ask_text(main, "New profile", "Profile name:", "Default")
    assert checked == [True]


def test_every_message_and_question_is_a_dialog_box(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    main = main_window(qtbot)
    parent = settings_window(qtbot, main)
    checked: list[bool] = []
    answer_on_show(monkeypatch, CMessageBox, main, checked)
    ownwindows.tell(parent, "Import profile", "The file could not be read, as it is not a profile of Chrono Thumbnails at all.")
    ownwindows.warn(None, "Factory reset", "Not every setting could be deleted.")
    assert not ownwindows.ask_yes_no(parent, "Delete profile", "Delete the profile A?")
    assert checked == [True, True, True]


def test_the_stop_question_and_the_factory_reset_warning_are_dialog_boxes(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # the two questions the program builds itself, with buttons of their own
    main = main_window(qtbot)
    parent = settings_window(qtbot, main)
    checked: list[bool] = []
    answer_on_show(monkeypatch, CMessageBox, main, checked)
    assert not main.ask_to_abort(BackgroundRun([], lambda video, cancelled, run: None, 1))  # closed without Yes, abort
    monkeypatch.setattr(ownwindows, "_choose", OWN_CHOOSE)  # the warning is made by ownwindows.choose (D-037)
    answer_on_show(monkeypatch, QDialog, main, checked)
    parent.factory_reset()  # closed without Reset: nothing is deleted
    assert checked == [True, True] and not leaving.LEAVING.asked
