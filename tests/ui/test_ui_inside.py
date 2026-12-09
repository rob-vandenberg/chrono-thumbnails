"""Changelist 3.0.134 of the owner: every dropdown list and menu opens inside its own window; Check for updates is 100 wide and
says Never; the language list shows 20 rows before it scrolls."""
import pytest
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QComboBox, QMenu, QPushButton, QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import FILES, GENERAL, UPDATES_OFF
from chrono_thumbnails.config.profile import Profile, save_profile
from chrono_thumbnails.config.settings import load_settings
from chrono_thumbnails.core.language import LANGUAGES
from chrono_thumbnails.ui.optionwindows import _combo_width
from chrono_thumbnails.ui.ownwindows import DropsDown
from chrono_thumbnails.ui.popupplace import place_inside
from chrono_thumbnails.ui.programscale import program_scale, scaled_size, set_program_scale
from chrono_thumbnails.ui.settingswindow import SettingsWindow
from tests.ui.test_ui_settingswindow import settings_window

# --- Version ------------------------------------------------------------
__version__ = "test_ui_inside.py 3.0.137"

# --- Version history ----------------------------------------------------
# v3.0.137: Settings > Files: the answers one under the other, every checkbox on its own line (the owner)
# v3.0.134: Initial: lists and menus inside their window, Check for updates 100 wide with Never, the language list 20 rows (the owner)


def inside_of(window: QWidget) -> QRect:
    """The inside of a window on the screen, without its title bar and frame."""
    return QRect(window.mapToGlobal(QPoint(0, 0)), window.size())


def general_window(qtbot: QtBot, shown: bool = False) -> SettingsWindow:
    save_profile(Profile("A"))
    window = SettingsWindow("A", load_settings(), None, GENERAL)
    qtbot.addWidget(window)
    if shown:
        window.show()
        qtbot.waitExposed(window)
    return window


def update_list(window: SettingsWindow) -> QComboBox:
    box = window.editors["update_check"].widget
    assert isinstance(box, QComboBox)
    return box


def widest(box: QComboBox) -> int:
    return max(_combo_width(box, box.itemText(index)) for index in range(box.count()))


@pytest.mark.english_words
def test_check_for_updates_is_100_wide_and_says_never_where_it_said_off(qtbot: QtBot) -> None:
    # 3.0.134, the owner: 100 pixels at 100 %; "Off" reads "Never", the value kept stays off
    box = update_list(general_window(qtbot))
    assert box.width() == 100
    assert box.itemText(box.findData(UPDATES_OFF)) == "Never"


def test_check_for_updates_is_100_wide_scaled_and_wider_only_where_its_words_need_it(qtbot: QtBot) -> None:
    # 3.0.134, the owner: in every language and at every scale, whatever the choice
    was = program_scale()
    try:
        set_program_scale(150)
        box = update_list(general_window(qtbot))
        for index in range(box.count()):
            box.setCurrentIndex(index)
            assert box.width() == max(scaled_size(100), widest(box)), box.currentText()
        assert scaled_size(100) == 150
    finally:
        set_program_scale(was)


def test_the_language_list_shows_20_rows_before_it_scrolls_and_the_other_lists_10(qtbot: QtBot) -> None:
    # 3.0.134, the owner: every language at once, without a scroll bar; the other lists keep Qt's 10
    window = general_window(qtbot, shown=True)
    lists = {key: editor.widget for key, editor in window.editors.items() if isinstance(editor.widget, QComboBox)}
    language = lists.pop("language")
    assert isinstance(language, QComboBox) and language.maxVisibleItems() == 20
    assert {box.maxVisibleItems() for box in lists.values() if isinstance(box, QComboBox)} == {10}
    assert language.count() == len(LANGUAGES) > 10
    language.showPopup()
    try:
        qtbot.waitUntil(lambda: language.view().isVisible())
        assert not language.view().verticalScrollBar().isVisible()
    finally:
        language.hidePopup()


def test_the_more_menu_opens_to_the_left_of_its_button_inside_the_window(qtbot: QtBot) -> None:
    # 3.0.134, the owner: the ⋮ menu stood half outside the Settings window
    window = settings_window(qtbot, shown=True)
    window.show_more()
    menu = window.more_menu
    try:
        qtbot.waitUntil(menu.isVisible)
        button = QRect(window.more_button.mapToGlobal(QPoint(0, 0)), window.more_button.size())
        assert inside_of(window).contains(menu.geometry())
        assert menu.geometry().right() == button.right() and menu.geometry().top() == button.bottom() + 1
    finally:
        menu.hide()


def small_window(qtbot: QtBot, width: int, height: int) -> QWidget:
    window = QWidget()
    qtbot.addWidget(window)
    window.resize(width, height)
    window.move(100, 100)  # the screen has room around it, so only the window's own edge can hold a list or menu in
    window.show()
    qtbot.waitExposed(window)
    return window


def test_a_menu_of_a_button_at_the_window_edge_opens_inside_its_window(qtbot: QtBot) -> None:
    # 3.0.134, the owner: every menu, also one Qt opens under its button (Change … on Tiles)
    window = small_window(qtbot, 300, 200)
    button = QPushButton("Change", window)
    menu = QMenu(button)
    for number in range(3):
        menu.addAction(f"a long choice of a menu, number {number}")
    button.setMenu(menu)
    button.move(300 - button.sizeHint().width(), 10)
    menu.popup(button.mapToGlobal(QPoint(0, button.height())))  # where Qt opens it; its own showMenu() waits for an answer
    try:
        qtbot.waitUntil(menu.isVisible)
        assert inside_of(window).contains(menu.geometry())
    finally:
        menu.hide()


def test_a_list_at_the_window_edge_opens_inside_its_window(qtbot: QtBot) -> None:
    # 3.0.134, the owner: a list wider than its box, at the right edge and near the bottom of its window
    window = small_window(qtbot, 300, 300)
    box = DropsDown(window)
    box.addItems([f"a choice wider than its box, number {number}" for number in range(5)])
    box.view().setMinimumWidth(260)
    box.setFixedWidth(80)
    box.move(215, 200)
    box.showPopup()
    popup = box.view().window()
    try:
        qtbot.waitUntil(popup.isVisible)
        assert inside_of(window).contains(popup.geometry())
    finally:
        box.hidePopup()


def test_a_list_taller_than_its_window_is_as_high_as_the_window_and_scrolls(qtbot: QtBot) -> None:
    # 3.0.134: inside the window, with a scroll bar for what does not fit
    window = small_window(qtbot, 300, 150)
    box = DropsDown(window)
    box.addItems([f"choice {number}" for number in range(40)])
    box.setMaxVisibleItems(40)
    box.move(10, 10)
    box.showPopup()
    popup = box.view().window()
    try:
        qtbot.waitUntil(popup.isVisible)
        assert inside_of(window).contains(popup.geometry()) and popup.height() == window.height()
        # what does not fit is scrolled to; whether by a scroll bar or by the style's arrows is the style's choice
        qtbot.waitUntil(lambda: box.view().verticalScrollBar().maximum() > 0)
    finally:
        box.hidePopup()


def test_a_menu_larger_than_its_window_stands_at_the_windows_top_left_corner() -> None:
    window = QRect(100, 100, 200, 150)
    assert place_inside(QRect(250, 120, 300, 80), window, True).topLeft() == window.topLeft()
    assert place_inside(QRect(250, 120, 100, 80), window, True) == QRect(200, 120, 100, 80)  # moved left just far enough
    assert place_inside(QRect(110, 200, 100, 80), window, False) == QRect(110, 170, 100, 80)  # moved up just far enough


# --- 3.0.137: Settings > Files, radio buttons one under the other, every checkbox on its own line (the owner) --------------------


def files_window(qtbot: QtBot) -> SettingsWindow:
    window = settings_window(qtbot, shown=True)
    window.sidebar.setCurrentItem(window.items[FILES])
    qtbot.waitUntil(lambda: window.editors["naming"].widget.isVisible())
    return window


def place_of(window: SettingsWindow, widget: QWidget) -> QPoint:
    return widget.mapTo(window, QPoint(0, 0))


def test_on_files_the_answers_stand_one_under_the_other_the_first_level_with_its_label(qtbot: QtBot) -> None:
    window = files_window(qtbot)
    for key in ("naming", "existing_sheets", "own_folder_on", "name_taken"):
        editor = window.editors[key]
        buttons = list(editor.options.values())
        lefts = {place_of(window, button).x() for button in buttons}
        tops = [place_of(window, button).y() for button in buttons]
        assert len(lefts) == 1 and tops == sorted(tops) and len(set(tops)) == len(tops), key
        assert editor.label is not None and abs(place_of(window, editor.label).y() - tops[0]) < buttons[0].height(), key


def test_on_files_every_checkbox_has_a_line_of_its_own(qtbot: QtBot) -> None:
    window = files_window(qtbot)
    each_video, each_run = window.editors["folder_per_job"].widget, window.editors["folder_per_run"].widget
    assert place_of(window, each_video).x() == place_of(window, each_run).x()
    assert place_of(window, each_run).y() > place_of(window, each_video).y()


def test_the_answers_of_one_group_start_at_the_same_place(qtbot: QtBot) -> None:
    window = files_window(qtbot)
    first = list(window.editors["existing_sheets"].options.values())[0]
    second = list(window.editors["name_taken"].options.values())[0]
    assert place_of(window, first).x() == place_of(window, second).x()


def test_a_choice_on_another_page_still_stands_side_by_side(qtbot: QtBot) -> None:
    window = settings_window(qtbot, shown=True)
    buttons = list(window.editors["grid_mode"].options.values())
    qtbot.waitUntil(lambda: buttons[0].isVisible())
    assert len({place_of(window, button).y() for button in buttons}) == 1
    assert len({place_of(window, button).x() for button in buttons}) == len(buttons)
