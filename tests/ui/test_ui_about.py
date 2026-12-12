"""The About window (APPLICATION-REQUIREMENTS 16, D-037)."""

from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import UPDATES_OFF
from chrono_thumbnails.core.programversion import program_version
from chrono_thumbnails.engine import updates
from chrono_thumbnails.ui import aboutwindow
from chrono_thumbnails.ui.aboutwindow import AboutWindow, without_hard_wraps
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.updatewindows import Updates
from tests.ui.test_ui_general import FakeMainWindow

# --- Version ------------------------------------------------------------
__version__ = "test_ui_about.py 3.1.150"

# --- Version history ----------------------------------------------------
# v3.1.150: Initial release (D-037)


def about_window(qtbot: QtBot, checks: Updates | None = None) -> AboutWindow:
    window = AboutWindow(checks)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    return window


def place_in(window: QWidget, part: QWidget) -> QRect:
    return QRect(part.mapTo(window, QPoint(0, 0)), part.size())


@pytest.mark.english_words
def test_f1_opens_one_about_window_titled_about_chrono_thumbnails(qtbot: QtBot) -> None:
    main = MainWindow()
    qtbot.addWidget(main)
    main.show()
    qtbot.waitExposed(main)
    keys = {shortcut.key().toString(): shortcut for shortcut in main.findChildren(QShortcut)}
    keys["F1"].activated.emit()  # as the key does: offscreen, no window is ever active to take it
    first = main.about
    assert first is not None and first.isVisible() and first.windowTitle() == "About Chrono Thumbnails"
    keys["F1"].activated.emit()
    assert main.about is first  # one at a time
    first.close_button.click()
    assert main.about is None


@pytest.mark.english_words
def test_the_three_lines_and_the_buttons(qtbot: QtBot) -> None:
    window = about_window(qtbot)
    assert window.name_line.text() == f"Chrono Thumbnails {program_version()}"
    assert window.copyright_line.text() == "Copyright © 2026 Rob Vandenberg"
    assert "https://github.com/rob-vandenberg/chrono-thumbnails" in window.link_line.text()
    assert window.check_button.text() == "Check for Update" and window.close_button.text() == "Close"
    assert window.close_button.isDefault()


def test_every_part_stands_where_section_16_1_puts_it_at_100_percent(qtbot: QtBot) -> None:
    window = about_window(qtbot)
    assert window.size() == QSize(640, 480) and window.minimumSize() == QSize(640, 480)
    assert place_in(window, window.icon) == QRect(18, 18, 80, 80)
    assert place_in(window, window.lines).left() == 18 + 80 + 18
    assert place_in(window, window.name_line).top() == 18  # line 1 at the top of the icon
    assert place_in(window, window.link_line).bottom() == 18 + 80 - 1  # line 3 at the bottom of the icon
    assert place_in(window, window.field) == QRect(18, 116, 580, 286)
    assert place_in(window, window.bar) == QRect(18 + 580 + 6, 116, 18, 286)
    assert place_in(window, window.check_button) == QRect(18, 480 - 18 - 36, 150, 36)
    assert place_in(window, window.close_button) == QRect(640 - 18 - 100, 480 - 18 - 36, 100, 36)
    assert place_in(window, window.answer).left() == 18 + 150 + 16 and window.answer.width() == 320
    text = window.font()
    assert text.pointSizeF() == pytest.approx(11.0, abs=0.3)
    assert window.name_line.font().bold() and window.name_line.font().pointSizeF() == pytest.approx(15.4, abs=0.3)


def test_a_larger_window_gives_all_the_extra_room_to_the_licence(qtbot: QtBot) -> None:
    window = about_window(qtbot)
    window.resize(840, 600)
    qtbot.waitUntil(lambda: window.field.width() == 780, timeout=3000)
    assert window.field.height() == 406 and place_in(window, window.icon) == QRect(18, 18, 80, 80)
    assert place_in(window, window.close_button).bottomRight() == QPoint(840 - 18 - 1, 600 - 18 - 1)


def test_the_licence_is_the_projects_own_with_the_focus_and_escape_closes(qtbot: QtBot) -> None:
    window = about_window(qtbot)
    licence = (Path(aboutwindow.__file__).resolve().parents[3] / "LICENSE").read_text("utf-8")
    assert window.text.toPlainText() == without_hard_wraps(licence)
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in window.text.toPlainText()
    assert window.focusWidget() is window.text
    assert window.bar.isVisible() and window.bar.maximum() > 0
    qtbot.keyClick(window.text, Qt.Key.Key_End)
    assert window.bar.value() == window.bar.maximum()
    qtbot.keyClick(window.text, Qt.Key.Key_Home)
    assert window.bar.value() == 0
    qtbot.keyClick(window.text, Qt.Key.Key_Down)
    assert window.bar.value() == window.text.verticalScrollBar().singleStep()
    qtbot.keyClick(window.text, Qt.Key.Key_Escape)
    assert not window.isVisible()


def test_hard_wraps_inside_sentences_are_taken_out() -> None:
    wrapped = ("        GNU AFFERO GENERAL PUBLIC LICENSE\n          Version 3\n\n  The licenses for most software are designed\n"
               "to take away your freedom.\n\nA new paragraph.\nA second sentence.")
    assert without_hard_wraps(wrapped) == ("        GNU AFFERO GENERAL PUBLIC LICENSE\n          Version 3\n\n"
                                           "  The licenses for most software are designed to take away your freedom.\n\nA new paragraph.\n"
                                           "A second sentence.")


def test_a_missing_licence_file_shows_an_empty_field(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(aboutwindow, "licence_file", lambda: tmp_path / "LICENSE")
    window = about_window(qtbot)
    assert window.text.toPlainText() == ""


@pytest.mark.english_words
def test_check_for_update_checks_even_with_never_and_answers_beside_it(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # APPLICATION-REQUIREMENTS 11.2 and 16.1 #9
    def check(by_hand: bool) -> updates.UpdateCheck:
        assert by_hand
        return updates.UpdateCheck(updates.CURRENT, "2.0.120")

    monkeypatch.setattr(updates, "check", check)
    window = about_window(qtbot, Updates(FakeMainWindow(), lambda: UPDATES_OFF))
    window.check_button.click()
    qtbot.waitUntil(lambda: window.answer.text() == "You have the newest version, 2.0.120.", timeout=3000)
