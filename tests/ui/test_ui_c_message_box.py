"""Every message box is a CMessageBox, which scales with the program's UI scaling (APPLICATION-REQUIREMENTS 2.1, D-038)."""
from collections.abc import Callable, Iterator

import pytest
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnails.ui import ownwindows, scaledstyle
from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.ui.programscale import scaled_size, set_program_scale

# --- Version ------------------------------------------------------------
__version__ = "test_ui_c_message_box.py 3.1.154"

# --- Version history ----------------------------------------------------
# v3.1.154: Initial: the message box scales, wraps, keeps a fixed size and answers as QMessageBox (D-038)

LONG_TEXT = ("The file could not be read, as it is not a profile of Chrono Thumbnails at all. Choose another file, or make a new "
             "profile in the Settings window and save it there before you import it again.")
SB = CMessageBox.StandardButton


@pytest.fixture(autouse=True)
def program_style(qtbot: QtBot) -> Iterator[None]:
    """Every test runs with the program's own scaled style and message boxes, and ends at 100 %, whatever it did."""
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier = application.style().name()
    scaledstyle.use_fusion(application, "linux")
    ownwindows.use_own_message_boxes()
    try:
        yield
    finally:
        set_program_scale(100)
        application.setStyle(earlier)


def when_the_box_stands(do: Callable[[CMessageBox], object]) -> None:
    """Does this to the next message box as soon as it stands, the way a person would; a box that never comes fails the test."""
    tries = [0]

    def look() -> None:
        box = QApplication.activeModalWidget()
        if isinstance(box, CMessageBox) and box.isVisible():
            do(box)
        elif tries[0] < 200:
            tries[0] += 1
            QTimer.singleShot(10, look)
        elif isinstance(box, QDialog):
            box.reject()  # another kind of box: closed, so the test fails instead of waiting for ever

    QTimer.singleShot(0, look)


def size_of_a_message_at(scale: int) -> QSize:
    """The size of the program's own message with a long text, at this UI scaling."""
    set_program_scale(scale)
    seen: list[QSize] = []

    def measure(box: CMessageBox) -> None:
        seen.append(box.size())
        QTest.keyClick(box, Qt.Key.Key_Return)

    when_the_box_stands(measure)
    ownwindows.tell(None, "Import profile", LONG_TEXT)
    assert len(seen) == 1
    return seen[0]


def test_a_message_of_the_program_grows_and_shrinks_with_the_ui_scaling(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 2.1: QMessageBox stays 500 pixels wide at every scale; CMessageBox scales both ways
    half, full, double = size_of_a_message_at(50), size_of_a_message_at(100), size_of_a_message_at(200)
    assert abs(half.width() * 2 - full.width()) <= 8 and abs(full.width() * 2 - double.width()) <= 8
    assert half.height() < full.height() < double.height()


def test_a_long_text_wraps_in_a_box_500_pixels_wide_at_100_and_a_short_text_stays_on_one_line(qtbot: QtBot) -> None:
    long_box = CMessageBox(CMessageBox.Icon.Information, "Import profile", LONG_TEXT, SB.Ok)
    short_box = CMessageBox(CMessageBox.Icon.Information, "Import profile", "Saved.", SB.Ok)
    for box in (long_box, short_box):
        qtbot.addWidget(box)
        box.show()
    long_text = long_box.findChild(QWidget, "qt_msgbox_label")
    short_text = short_box.findChild(QWidget, "qt_msgbox_label")
    assert long_text is not None and short_text is not None
    # as QMessageBox: the box is 500 wide, the text gets what the edges and the icon leave of it
    assert long_box.width() == 500 and long_text.width() == 500 - 12 - 48 - 18 - 12
    assert long_text.height() > 2 * short_text.height()
    assert short_box.width() < long_box.width()


def test_a_box_open_while_the_scale_changes_fits_itself_again(qtbot: QtBot) -> None:
    box = CMessageBox(CMessageBox.Icon.Warning, "Factory reset", LONG_TEXT, SB.Ok)
    qtbot.addWidget(box)
    box.show()
    at_full = box.width()
    set_program_scale(150)
    qtbot.waitUntil(lambda: abs(box.width() - at_full * 1.5) <= 8)


def test_the_box_has_a_fixed_size_and_no_minimize_or_maximize_button(qtbot: QtBot) -> None:
    box = CMessageBox(CMessageBox.Icon.Question, "Delete profile", "Delete the profile A?", SB.Yes | SB.No)
    qtbot.addWidget(box)
    box.show()
    assert box.minimumSize() == box.maximumSize() == box.size()
    flags = box.windowFlags()
    assert not flags & Qt.WindowType.WindowMinimizeButtonHint and not flags & Qt.WindowType.WindowMaximizeButtonHint


def test_the_gaps_follow_the_spacing_standard_and_the_icon_scales(qtbot: QtBot) -> None:
    set_program_scale(150)
    box = CMessageBox(CMessageBox.Icon.Information, "Import profile", "Saved.", SB.Ok)
    qtbot.addWidget(box)
    box.show()
    icon = box.findChild(QWidget, "qt_msgboxex_icon_label")
    text = box.findChild(QWidget, "qt_msgbox_label")
    buttons = box.findChild(QWidget, "qt_msgbox_buttonbox")
    assert icon is not None and text is not None and buttons is not None
    assert icon.geometry().topLeft().x() == scaled_size(12) == icon.geometry().topLeft().y()
    assert icon.width() == scaled_size(48)
    assert text.geometry().left() - icon.geometry().right() - 1 == scaled_size(18)
    lowest = max(icon.geometry().bottom(), text.geometry().bottom())
    shown_buttons = [each for each in box.buttons() if each.isVisible()]
    assert shown_buttons[0].mapTo(box, shown_buttons[0].rect().topLeft()).y() - lowest - 1 == scaled_size(24)


@pytest.mark.parametrize(("key", "answer"), [(Qt.Key.Key_Escape, SB.No), (Qt.Key.Key_Return, SB.Yes)])
def test_esc_gives_no_and_enter_gives_the_default_of_a_question(qtbot: QtBot, key: Qt.Key, answer: CMessageBox.StandardButton) -> None:
    when_the_box_stands(lambda box: QTest.keyClick(box, key))
    assert CMessageBox.question(None, "Delete profile", "Delete the profile A?", SB.Yes | SB.No, SB.Yes) == answer


def test_the_close_button_gives_the_escape_button(qtbot: QtBot) -> None:
    when_the_box_stands(lambda box: box.close())
    assert CMessageBox.warning(None, "Unsaved changes", "Save the changes?", SB.Save | SB.Discard | SB.Cancel) == SB.Cancel


def test_a_box_without_an_escape_button_stays_open_on_the_close_button(qtbot: QtBot) -> None:
    box = CMessageBox(CMessageBox.Icon.Question, "Choose", "Which one?", SB.Yes | SB.Save)
    qtbot.addWidget(box)
    box.show()
    box.close()
    assert box.isVisible()


def test_a_button_of_its_own_gives_its_place_and_2_and_is_the_clicked_button(qtbot: QtBot) -> None:
    box = CMessageBox(CMessageBox.Icon.Question, "Stop", "Are you sure?")
    qtbot.addWidget(box)
    abort = box.addButton("Yes, abort", CMessageBox.ButtonRole.DestructiveRole)
    go_on = box.addButton("Continue processing", CMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(go_on)
    when_the_box_stands(lambda shown: abort.click())
    assert box.exec() == 2 and box.clickedButton() is abort
    when_the_box_stands(lambda shown: QTest.keyClick(shown, Qt.Key.Key_Escape))
    assert box.exec() == 3 and box.clickedButton() is go_on


def test_a_box_asked_for_no_buttons_gets_ok(qtbot: QtBot) -> None:
    box = CMessageBox(CMessageBox.Icon.Information, "Import profile", "Saved.")
    qtbot.addWidget(box)
    box.show()
    assert box.standardButtons() == SB.Ok and box.defaultButton() is None


def test_the_detailed_text_opens_under_a_button_and_the_box_stays_fixed(qtbot: QtBot) -> None:
    box = CMessageBox(CMessageBox.Icon.Critical, "Error", "The sheet could not be saved.", SB.Ok)
    box.setDetailedText("Disk full")
    qtbot.addWidget(box)
    box.show()
    closed = box.size()
    details = [each for each in box.buttons() if box.buttonRole(each) == CMessageBox.ButtonRole.ActionRole]
    assert len(details) == 1
    details[0].click()
    assert box.height() > closed.height() and box.minimumSize() == box.maximumSize() and box.detailedText() == "Disk full"
    assert box.isVisible()
