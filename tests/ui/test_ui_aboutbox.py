"""The About window is CAboutBox, the shared one (application requirements 16, D-040)."""

from collections.abc import Iterator

import pytest
from PySide6.QtCore import QSize
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import UPDATES_OFF
from chrono_thumbnails.core import language
from chrono_thumbnails.core.language import _
from chrono_thumbnails.core.programversion import program_version
from chrono_thumbnails.engine import updates
from chrono_thumbnails.ui import aboutbox, languageswitch
from chrono_thumbnails.ui.aboutbox import about_box, licence_file
from chrono_thumbnails.ui.c_about_box import CAboutBox
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.programscale import set_program_scale
from chrono_thumbnails.ui.themes import DARK, LIGHT, colour, set_theme_in_use, theme_in_use
from chrono_thumbnails.ui.updatewindows import Updates
from tests.ui.test_ui_general import FakeMainWindow

# --- Version ------------------------------------------------------------
__version__ = "test_ui_aboutbox.py 3.1.161"

# --- Version history ----------------------------------------------------
# v3.1.161: Initial release (D-040)


@pytest.fixture
def at_100_percent() -> Iterator[None]:
    try:
        yield
    finally:
        set_program_scale(100)


def main_window(qtbot: QtBot) -> MainWindow:
    main = MainWindow()
    qtbot.addWidget(main)
    main.show()
    qtbot.waitExposed(main)
    return main


def press_f1(main: MainWindow) -> CAboutBox:
    keys = {shortcut.key().toString(): shortcut for shortcut in main.findChildren(QShortcut)}
    keys["F1"].activated.emit()  # as the key does: offscreen, no window is ever active to take it
    box = main.about
    assert box is not None
    return box


def a_box(qtbot: QtBot, checks: Updates | None = None) -> CAboutBox:
    box = about_box(checks if checks is not None else Updates(FakeMainWindow(), lambda: UPDATES_OFF))  # the program keeps its own
    qtbot.addWidget(box)
    box.show()
    qtbot.waitExposed(box)
    return box


def test_f1_opens_one_caboutbox_with_the_programs_data(qtbot: QtBot) -> None:
    main = main_window(qtbot)
    box = press_f1(main)
    assert isinstance(box, CAboutBox) and box.isVisible()
    assert box.windowTitle() == _("About {program}").format(program="Chrono Thumbnails")
    assert box.name_line.text() == f"Chrono Thumbnails {program_version()}" and not program_version().startswith("v")
    assert box.copyright_line.text() == "Copyright © 2026 Rob Vandenberg"
    assert "https://github.com/rob-vandenberg/chrono-thumbnails" in box.link_line.text()
    assert box.program.license_file == licence_file() and not box.program.icon.isNull()
    assert box.text.toPlainText() == licence_file().read_text("utf-8").strip("\n")  # the project's LICENSE, as it stands
    assert box.check_button.isVisible() and box.close_button.isDefault()
    assert press_f1(main) is box  # one at a time
    box.close_button.click()
    assert main.about is None


@pytest.mark.usefixtures("at_100_percent")
def test_it_scales_with_the_program_also_while_it_is_open(qtbot: QtBot) -> None:
    box = a_box(qtbot)
    assert box.minimumSize() == QSize(640, 480) and box.field.minimumSize() == QSize(580, 286)
    set_program_scale(150)
    assert box.minimumSize() == QSize(960, 720) and box.field.minimumSize() == QSize(870, 429)
    assert box.close_button.size() == QSize(150, 54) and box.field.radius == pytest.approx(6.0)
    set_program_scale(100)
    assert box.minimumSize() == QSize(640, 480)


def test_the_licence_field_s_border_is_the_themes_frame_colour(qtbot: QtBot) -> None:
    box = a_box(qtbot)
    was = theme_in_use()
    try:
        for theme in (DARK, LIGHT):
            set_theme_in_use(theme)
            assert CAboutBox.frameColour(box.field.palette()) == colour("frame")
    finally:
        set_theme_in_use(was)


@pytest.mark.english_words
def test_check_for_update_checks_even_with_never_and_answers_beside_it(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # application requirements 11.6
    def check(by_hand: bool) -> updates.UpdateCheck:
        assert by_hand
        return updates.UpdateCheck(updates.CURRENT, "2.0.120")

    monkeypatch.setattr(updates, "check", check)
    checks = Updates(FakeMainWindow(), lambda: UPDATES_OFF)  # held, as the main window holds its own
    box = a_box(qtbot, checks)
    box.check_button.click()
    qtbot.waitUntil(lambda: box.answer.text() == "You have the newest version, 2.0.120.", timeout=3000)


def test_it_opens_again_at_the_size_and_place_it_was_left(qtbot: QtBot) -> None:
    main = main_window(qtbot)
    box = press_f1(main)
    box.resize(800, 600)
    qtbot.waitUntil(lambda: box.size() == QSize(800, 600))
    box.close_button.click()
    assert main.settings.window_places.get(aboutbox.PLACE, "").split(",")[2:] == ["800", "600"]
    again = press_f1(main)
    assert again is not box
    qtbot.waitUntil(lambda: again.size() == QSize(800, 600))


def test_its_texts_follow_a_change_of_language(qtbot: QtBot) -> None:
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    box = a_box(qtbot)
    was = language.in_use()
    languageswitch.install()
    try:
        languageswitch.switch(application, "nl")
        assert box.windowTitle() == "Over Chrono Thumbnails" and box.close_button.text() == "Sluiten"
        assert box.check_button.text() == "Controleren op update"
    finally:
        languageswitch.switch(application, was)
