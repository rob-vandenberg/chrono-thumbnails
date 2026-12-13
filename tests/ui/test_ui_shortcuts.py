"""The keys of the Settings window and the section Keyboard shortcuts (D-039, the application requirements, section 19)."""
import json
from collections.abc import Callable

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent, QShortcut
from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QLabel, QPlainTextEdit, QSlider, QSpinBox, QToolButton, QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import FILES, GENERAL, KEYBOARD, LAYOUT, PROGRAM, TABS
from chrono_thumbnails.config.settings import load_settings, settings_file
from chrono_thumbnails.core.language import _
from chrono_thumbnails.config.shortcuts import BY_ACTION, checked_shortcuts, default_shortcuts
from chrono_thumbnails.ui import shortcutpage
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.programscale import program_scale, set_program_scale
from chrono_thumbnails.ui.settingswindow import SettingsWindow
from chrono_thumbnails.ui.shortcutpage import KeyDialog, ShortcutPage
from tests.ui.test_ui_settingswindow import settings_window
from tests.ui.test_ui_windows import Chooses

# --- Version ------------------------------------------------------------
__version__ = "test_ui_shortcuts.py 3.1.158"

# --- Version history ----------------------------------------------------
# v3.1.158: Initial release (D-039)


def active(qtbot: QtBot, window: SettingsWindow) -> SettingsWindow:
    """The window in front, so its keys work as they do for a person."""
    window.activateWindow()
    qtbot.waitUntil(lambda: QApplication.activeWindow() is window)
    return window


def press(qtbot: QtBot, widget: QWidget, key: Qt.Key, modifiers: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier) -> None:
    widget.setFocus()
    qtbot.keyClick(widget, key, modifiers)


def answers(key: str | None) -> Callable[[QWidget, str], str | None]:
    """In place of the dialog box: this key pressed, or None for Cancel."""
    def ask(parent: QWidget, action: str) -> str | None:
        return key
    return ask


def refused_into(refused: list[str]) -> Callable[[QWidget, str], None]:
    def say(parent: QWidget, key: str) -> None:
        refused.append(key)
    return say


def widget_row(page: ShortcutPage, index: int) -> int:
    """The row of the grid's item at this index."""
    position = page.grid.getItemPosition(index)
    assert isinstance(position, tuple)
    row = position[0]
    assert isinstance(row, int)
    return row


def page_of(window: SettingsWindow) -> str:
    return window.page()


def test_ctrl_b_opens_and_closes_the_drawing_and_does_nothing_on_general(qtbot: QtBot) -> None:
    # the owner, 3.1.158: as the (i) and the strip, wherever the focus is on a profile page
    window = active(qtbot, settings_window(qtbot, shown=True))
    qtbot.waitUntil(lambda: window.pane.isVisible())
    press(qtbot, window.sidebar, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
    assert not window.pane.isVisible() and not window.info_button.isChecked()
    press(qtbot, window.sidebar, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
    assert window.pane.isVisible() and window.info_button.isChecked()
    window.sidebar.setCurrentItem(window.items[GENERAL])
    press(qtbot, window.sidebar, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
    assert window.settings.sketch_open  # nothing changed on General
    window.sidebar.setCurrentItem(window.items[LAYOUT])
    assert window.pane.isVisible()


def test_page_up_and_page_down_go_through_every_section_and_stop_at_both_ends(qtbot: QtBot) -> None:
    # the owner, 3.1.158: in the sidebar's order, Keyboard shortcuts last; no jumping round to the other end
    window = active(qtbot, settings_window(qtbot, shown=True))
    window.sidebar.setCurrentItem(window.items[GENERAL])
    seen = [page_of(window)]
    for _step in range(len(TABS)):
        press(qtbot, window.sidebar, Qt.Key.Key_PageDown)
        seen.append(page_of(window))
    assert seen == [*TABS, KEYBOARD] and TABS[-1] == KEYBOARD  # the last press stays on the last section
    for _step in range(len(TABS)):
        press(qtbot, window.sidebar, Qt.Key.Key_PageUp)
    assert page_of(window) == GENERAL


def test_page_down_changes_the_section_from_the_slider_and_from_text_but_not_from_a_number_box_or_a_dropdown(qtbot: QtBot) -> None:
    # the owner, 3.1.158: a number box and a dropdown keep the key; anywhere else the window takes it; the slider never moves by it
    window = active(qtbot, settings_window(qtbot, shown=True))
    window.sidebar.setCurrentItem(window.items[GENERAL])
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider)
    value = slider.value()
    press(qtbot, slider, Qt.Key.Key_PageDown)
    assert page_of(window) == LAYOUT and slider.value() == value
    window.sidebar.setCurrentItem(window.items["Header"])
    text = window.pages["Header"].findChild(QPlainTextEdit)
    assert isinstance(text, QPlainTextEdit)
    press(qtbot, text, Qt.Key.Key_PageDown)
    assert page_of(window) == "Background"
    window.sidebar.setCurrentItem(window.items[FILES])
    for kind in (QSpinBox, QComboBox):
        box = next(widget for page in (FILES, PROGRAM) for widget in window.pages[page].findChildren(kind) if widget.isVisibleTo(window.pages[page]))
        page = next(name for name in (FILES, PROGRAM) if window.pages[name].isAncestorOf(box))
        window.sidebar.setCurrentItem(window.items[page])
        qtbot.waitUntil(box.isVisible)
        press(qtbot, box, Qt.Key.Key_PageDown)
        assert page_of(window) == page, kind.__name__  # the box had it


def test_the_slider_itself_never_moves_by_page_up_or_page_down(qtbot: QtBot) -> None:
    # the owner, 3.1.158: also when another key is given to the sections; the arrow keys still move it 5 %
    window = settings_window(qtbot, shown=True)
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider)
    value = slider.value()
    for key in (Qt.Key.Key_PageUp, Qt.Key.Key_PageDown):
        QApplication.sendEvent(slider, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))
        assert slider.value() == value
    assert slider.singleStep() == 5


def test_the_list_shows_esc_in_grey_then_every_action_with_its_keys_and_buttons(qtbot: QtBot) -> None:
    # section 19.2: a row per key, × and + on the first, only × on a further one, "no key" in grey with only +
    shortcuts = default_shortcuts()
    shortcuts["about"].clear()
    page = ShortcutPage(shortcuts, lambda: None)
    qtbot.addWidget(page)
    page.show()
    texts = [label.text() for label in page.findChildren(QLabel) if label.isVisible()]
    assert texts[:2] == [_("Stop"), "Esc"]
    assert ("start", "Ctrl+Return") in page.buttons and ("start", "Ctrl+Enter") in page.buttons and ("start", "+") in page.buttons
    plus, first, second = page.buttons[("start", "+")], page.buttons[("start", "Ctrl+Return")], page.buttons[("start", "Ctrl+Enter")]
    assert plus.y() == first.y() < second.y()  # + on the action's first row only
    assert ("about", "+") in page.buttons and not any(action == "about" and which != "+" for action, which in page.buttons)
    grey = [label for label in page.findChildren(QLabel) if label.isVisible() and label.foregroundRole() == label.palette().ColorRole.PlaceholderText]
    assert len(grey) == 3  # Stop, Esc and "no key"


@pytest.mark.parametrize("scale", [100, 150])
def test_the_gap_between_a_key_and_its_buttons_is_24_scaled(qtbot: QtBot, scale: int) -> None:
    # section 19.2.7
    was = program_scale()
    try:
        set_program_scale(scale)
        page = ShortcutPage(default_shortcuts(), lambda: None)
        qtbot.addWidget(page)
        page.resize(round(900 * scale / 100), page.sizeHint().height())
        page.show()
        qtbot.waitExposed(page)
        keys = [label for label in page.findChildren(QLabel) if label.isVisible() and label.text() in ("Ctrl+Return", "Shift+Ins")]
        key_column_end = max(label.x() + label.width() for label in keys)  # the key column ends at its widest key
        cross = page.buttons[("start", "Ctrl+Return")]
        assert cross.x() - key_column_end == round(24 * scale / 100)
        assert cross.width() == round(24 * scale / 100)
    finally:
        set_program_scale(was)


def test_plus_adds_the_key_pressed_and_cross_removes_a_key_at_once(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # sections 19.3 and 19.4
    changed: list[int] = []
    shortcuts = default_shortcuts()
    page = ShortcutPage(shortcuts, lambda: changed.append(1))
    qtbot.addWidget(page)
    monkeypatch.setattr(shortcutpage, "ask_key", answers("Ctrl+O"))
    page.buttons[("add_files", "+")].click()
    assert shortcuts["add_files"] == ["Ins", "Ctrl+O"] and ("add_files", "Ctrl+O") in page.buttons
    page.buttons[("add_files", "Ins")].click()
    assert shortcuts["add_files"] == ["Ctrl+O"] and changed == [1, 1]
    stretched = [row for row in range(page.grid.rowCount()) if page.grid.rowStretch(row)]
    used = [widget_row(page, index) for index in range(page.grid.count())]
    assert len(stretched) == 1 and stretched[0] > max(used)  # a reviewer of 3.1.158: only the room below the list stretches
    monkeypatch.setattr(shortcutpage, "ask_key", answers(None))  # Cancel or Esc in the dialog box
    page.buttons[("add_files", "+")].click()
    assert shortcuts["add_files"] == ["Ctrl+O"] and changed == [1, 1]


def test_the_dialog_box_takes_the_next_key_but_not_a_modifier_alone_and_esc_cancels(qtbot: QtBot) -> None:
    # section 19.3: Shift, Ctrl, Alt or Meta alone is no key; Esc cancels, so it can never be given
    dialog = KeyDialog("Add files", None)
    qtbot.addWidget(dialog)
    assert dialog.windowTitle() == _("Press the new key")
    QApplication.sendEvent(dialog, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Control, Qt.KeyboardModifier.ControlModifier))
    assert dialog.key is None and dialog.result() == 0
    QApplication.sendEvent(dialog, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_O, Qt.KeyboardModifier.ControlModifier))
    assert dialog.key == "Ctrl+O" and dialog.result() == QDialog.DialogCode.Accepted
    other = KeyDialog("Add files", None)
    qtbot.addWidget(other)
    QApplication.sendEvent(other, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier))
    assert other.key is None and other.result() == QDialog.DialogCode.Rejected
    third = KeyDialog("Add files", None)
    qtbot.addWidget(third)
    QApplication.sendEvent(third, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Backtab, Qt.KeyboardModifier.ShiftModifier))
    assert third.key == "Shift+Tab"  # taken, so the page can refuse it as reserved


def test_a_key_of_another_action_moves_only_after_ok_and_a_reserved_key_is_refused(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # sections 19.5 and 19.6; the same key may stand in both windows, as the window makes clear which action runs
    shortcuts = default_shortcuts()
    page = ShortcutPage(shortcuts, lambda: None)
    qtbot.addWidget(page)
    asked: list[tuple[str, str, str]] = []
    answer = [False]

    def reassign(parent: QWidget, key: str, owner: str, action: str) -> bool:
        asked.append((key, owner, action))
        return answer[0]

    monkeypatch.setattr(shortcutpage, "ask_reassign", reassign)
    monkeypatch.setattr(shortcutpage, "ask_key", answers("Del"))
    page.buttons[("add_files", "+")].click()  # Cancel: nothing changes
    assert asked == [("Del", _("Remove"), _("Add files"))] and shortcuts["remove"] == ["Del"] and shortcuts["add_files"] == ["Ins"]
    answer[0] = True
    page.buttons[("add_files", "+")].click()  # OK: the key moves
    assert shortcuts["remove"] == [] and shortcuts["add_files"] == ["Ins", "Del"]
    monkeypatch.setattr(shortcutpage, "ask_key", answers("Ctrl+B"))
    page.buttons[("about", "+")].click()  # Ctrl+B of the Settings window: no question, the main window makes it clear
    assert len(asked) == 2 and shortcuts["about"] == ["F1", "Ctrl+B"] and shortcuts["drawing"] == ["Ctrl+B"]
    refused: list[str] = []
    monkeypatch.setattr(shortcutpage, "say_reserved", refused_into(refused))
    for key in ("Tab", "Shift+Tab", "Return", "Enter", "Space", "Left", "Right", "Up", "Down"):
        monkeypatch.setattr(shortcutpage, "ask_key", answers(key))
        page.buttons[("about", "+")].click()
    assert len(refused) == 9 and shortcuts["about"] == ["F1", "Ctrl+B"]


def test_the_keys_are_kept_by_ok_given_back_by_cancel_and_reset_by_restore_defaults(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # section 19.4.2: as every setting
    window = settings_window(qtbot, shown=True)
    window.sidebar.setCurrentItem(window.items[KEYBOARD])
    window.shortcut_page.buttons[("about", "F1")].click()
    assert window.pending() and window.apply_button.isEnabled()
    Chooses(monkeypatch, "discard")
    window.reject()  # Cancel: given back
    assert window.settings.shortcuts["about"] == ["F1"]
    window = settings_window(qtbot, shown=True)
    window.sidebar.setCurrentItem(window.items[KEYBOARD])
    window.shortcut_page.buttons[("about", "F1")].click()
    window.ok_button.click()
    assert json.loads(settings_file().read_text(encoding="utf-8"))["shortcuts"]["about"] == []
    assert load_settings().shortcuts["about"] == []
    window = settings_window(qtbot, settings=load_settings(), shown=True)
    window.sidebar.setCurrentItem(window.items[KEYBOARD])
    Chooses(monkeypatch, "restore")
    window.defaults_button.click()
    assert window.settings.shortcuts == default_shortcuts() and ("about", "F1") in window.shortcut_page.buttons


def test_a_key_changed_in_settings_works_in_the_main_window_after_ok(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # section 19.1.2: OK puts the keys to work at once
    window = MainWindow()
    qtbot.addWidget(window)
    window.settings.shortcuts["about"] = ["Ctrl+H"]
    window.follow_shortcuts()
    keys = {shortcut.key().toString() for shortcut in window.shortcuts if shortcut.isEnabled()}
    assert "Ctrl+H" in keys and "F1" not in keys
    assert any(shortcut.key().toString() == "Esc" for shortcut in window.findChildren(QShortcut))  # Esc stays


def test_a_damaged_list_of_keys_keeps_what_can_be_read() -> None:
    # OR-4: an action the file does not name has its keys by default; a reserved, empty or doubled key is left out
    found = checked_shortcuts({"about": ["F2", "F2", "Tab", "", 5], "remove": "Del", "start": []})
    assert found["about"] == ["F2"] and found["remove"] == ["Del"] and found["start"] == [] and found["clear"] == ["Ctrl+Del"]
    assert checked_shortcuts("nonsense") == default_shortcuts() and set(BY_ACTION) == set(default_shortcuts())
