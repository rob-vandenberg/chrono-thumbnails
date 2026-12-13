"""The Keyboard shortcuts section of the Settings window (D-039, the application requirements, section 19): one list with a row per
key, the dialog box that asks for a new key, and the two questions that keep a key from being ambiguous or reserved."""
from collections.abc import Callable
from typing import override

from PySide6.QtCore import QEvent, QKeyCombination, QMargins, QSize, Qt
from PySide6.QtGui import QKeyEvent, QKeySequence, QPalette
from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QLayoutItem, QPushButton, QSizePolicy, QSpacerItem, QToolButton, QVBoxLayout, QWidget

from chrono_thumbnails.config.shortcuts import (ACTIONS, ESCAPE_ACTION, ESCAPE_KEY, MAIN_WINDOW, RESERVED, SETTINGS_WINDOW, Action,
                                                owner_of)
from chrono_thumbnails.core.language import N_, _
from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.ui.ownwindows import own_window, warn
from chrono_thumbnails.ui.programscale import scaled_size, when_scaled
from chrono_thumbnails.ui.scaledsizes import set_scaled_fixed_size, set_scaled_margins, set_scaled_spacing
from chrono_thumbnails.ui.windowplace import fixed_dialog

# --- Version ------------------------------------------------------------
__version__ = "shortcutpage.py 3.1.158"

# --- Version history ----------------------------------------------------
# v3.1.158: Initial release (D-039)

TITLE = N_("Keyboard shortcuts")
GAP = 6  # pixels at 100 % between rows and between the two buttons (the application requirements 2.6)
BEFORE_BUTTONS = 24  # pixels at 100 % between a key and its buttons (section 19.2.7)
BUTTON = 24  # pixels at 100 %: the square of × and +
ABOVE_HEADING = 6  # pixels at 100 % added above a group's heading, so it stands 18 below the row before it
MODIFIERS = Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.MetaModifier
ALONE = {Qt.Key.Key_Shift, Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Meta, Qt.Key.Key_AltGr, Qt.Key.Key_Super_L, Qt.Key.Key_Super_R,
         Qt.Key.Key_Hyper_L, Qt.Key.Key_Hyper_R, Qt.Key.Key_CapsLock, Qt.Key.Key_NumLock, Qt.Key.Key_ScrollLock, Qt.Key.Key_unknown}


def key_of(event: QKeyEvent) -> str | None:
    """The key pressed, as it is kept ("Ctrl+B"); None for Shift, Ctrl, Alt or Meta alone, which is no key (section 19.3.3)."""
    key = Qt.Key(event.key())
    if key in ALONE:
        return None
    modifiers = event.modifiers() & MODIFIERS  # the keypad's own mark left out: Enter on the keypad is Enter
    if key == Qt.Key.Key_Backtab:  # Shift+Tab arrives as a key of its own
        key = Qt.Key.Key_Tab
        modifiers |= Qt.KeyboardModifier.ShiftModifier
    return QKeySequence(QKeyCombination(modifiers, key)).toString(QKeySequence.SequenceFormat.PortableText)


def key_name(key: str) -> str:
    """A kept key as this computer writes it."""
    return QKeySequence(key, QKeySequence.SequenceFormat.PortableText).toString(QKeySequence.SequenceFormat.NativeText) or key


class KeyDialog(QDialog):
    """ "Press the new key": the next key pressed is the answer; Esc and Cancel give none (section 19.3)."""

    def __init__(self, action: str, parent: QWidget | None) -> None:
        super().__init__(own_window(parent))
        self.setWindowTitle(_("Press the new key"))
        self.key: str | None = None
        column = QVBoxLayout(self)
        set_scaled_margins(column, QMargins(12, 12, 12, 12))
        set_scaled_spacing(column, 24)
        column.addWidget(QLabel(_('Press a key for "{action}"').format(action=action)))
        row = QHBoxLayout()
        row.addStretch(1)
        self.cancel_button = QPushButton(_("Cancel"))
        self.cancel_button.setAutoDefault(False)
        self.cancel_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # every key comes to the dialog box, Tab and Enter included
        self.cancel_button.clicked.connect(self.reject)
        row.addWidget(self.cancel_button)
        column.addLayout(row)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @override
    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ShortcutOverride:  # no shortcut of a window takes the key that is being chosen
            event.accept()
            return True
        if event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent):
            if event.key() == Qt.Key.Key_Escape and not event.modifiers() & MODIFIERS:
                self.reject()
            elif (key := key_of(event)) is not None:
                self.key = key
                self.accept()
            return True
        return super().event(event)


def ask_key(parent: QWidget, action: str) -> str | None:
    dialog = KeyDialog(action, parent)
    fixed_dialog(dialog)
    try:
        dialog.setFocus()
        return dialog.key if dialog.exec() == QDialog.DialogCode.Accepted else None
    finally:
        dialog.deleteLater()


def ask_reassign(parent: QWidget, key: str, owner: str, action: str) -> bool:
    """The question of section 19.5.2; True for OK. Cancel is the default."""
    box = CMessageBox(CMessageBox.Icon.Question, _(TITLE), _("This key has already been assigned"),
                      CMessageBox.StandardButton.Ok | CMessageBox.StandardButton.Cancel, own_window(parent))
    box.setInformativeText(_('{key} is assigned to "{owner}". Reassign it to "{action}"?').format(key=key, owner=owner, action=action))
    box.setDefaultButton(CMessageBox.StandardButton.Cancel)
    fixed_dialog(box)
    try:
        box.exec()
        clicked = box.clickedButton()
        return clicked is not None and box.standardButton(clicked) == CMessageBox.StandardButton.Ok
    finally:
        box.deleteLater()


def say_reserved(parent: QWidget, key: str) -> None:
    """The warning of section 19.6.2."""
    warn(parent, _(TITLE), _("The {key} key is reserved and cannot be assigned.").format(key=key))


class ShortcutPage(QWidget):
    """The list: Esc first in grey, then each window's actions under its heading; an action has a row per key, the first with × and
    +, each further one with ×; an action without a key shows "no key" in grey and +. The keys are changed in place in shortcuts."""

    def __init__(self, shortcuts: dict[str, list[str]], changed: Callable[[], None]) -> None:
        super().__init__()
        self.shortcuts = shortcuts
        self.changed = changed
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        set_scaled_spacing(self.grid, GAP)
        self.grid.setColumnStretch(0, 1)
        self.buttons: dict[tuple[str, str], QToolButton] = {}  # (action, "×" key or "+") -> its button, for the tests and the focus
        self.rebuild()
        when_scaled(self, self.rebuild)

    def show_keys(self, shortcuts: dict[str, list[str]]) -> None:
        """Other keys in place, as Cancel and Restore Defaults give them."""
        self.shortcuts.clear()
        self.shortcuts.update({action: list(keys) for action, keys in shortcuts.items()})
        self.rebuild()

    def rebuild(self) -> None:
        while (item := self.grid.takeAt(0)) is not None:
            _forget(item)
        for old in range(self.grid.rowCount()):  # Qt keeps a row's stretch and height when its items go: the rows start afresh
            self.grid.setRowStretch(old, 0)
            self.grid.setRowMinimumHeight(old, 0)
        self.buttons.clear()
        row = 0
        # a column with nothing in it gets no room in Qt, so the gap between the keys and the buttons is a fixed item of its own;
        # Qt puts the spacing on one side of an empty item only, so with it the gap is 24 (section 19.2.7)
        self.grid.addItem(QSpacerItem(scaled_size(BEFORE_BUTTONS - GAP), 0, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum), row, 2)
        self._label(ESCAPE_ACTION, row, 0, grey=True)
        self._label(ESCAPE_KEY, row, 1, grey=True, as_key=True)
        row += 1
        for window in (MAIN_WINDOW, SETTINGS_WINDOW):
            self.grid.setRowMinimumHeight(row, scaled_size(ABOVE_HEADING))
            row += 1
            self._label(window, row, 0)
            row += 1
            for action in (action for action in ACTIONS if action.window == window):
                row = self._action_rows(action, row)
        self.grid.setRowStretch(row, 1)

    def _action_rows(self, action: Action, row: int) -> int:
        """The action's rows from row on; gives the row after them."""
        keys = self.shortcuts.get(action.key, [])
        self._label(action.name, row, 0, wraps=True)
        self._button("+", action, "+", row, 4, lambda _checked=False, action=action: self.add(action))  # on the first row (19.2.5)
        if not keys:
            self._label(N_("no key"), row, 1, grey=True)
            return row + 1
        for index, key in enumerate(keys):
            self._label(key, row + index, 1, as_key=True)
            self._button("×", action, key, row + index, 3, lambda _checked=False, action=action, key=key: self.remove(action, key))
        return row + len(keys)

    def _label(self, text: str, row: int, column: int, grey: bool = False, wraps: bool = False, as_key: bool = False) -> None:
        label = QLabel(key_name(text) if as_key else _(text))
        label.setWordWrap(wraps)
        if grey:
            label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        label.setSizePolicy(QSizePolicy.Policy.Preferred if column == 0 else QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        self.grid.addWidget(label, row, column, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

    def _button(self, text: str, action: Action, which: str, row: int, column: int, pressed: Callable[[bool], None]) -> None:
        button = QToolButton()
        button.setText(text)
        set_scaled_fixed_size(button, QSize(BUTTON, BUTTON))
        button.clicked.connect(pressed)
        self.buttons[(action.key, which)] = button
        self.grid.addWidget(button, row, column)

    def remove(self, action: Action, key: str) -> None:
        """× takes the key away at once, without a question (section 19.4)."""
        keys = self.shortcuts.get(action.key, [])
        if key in keys:
            keys.remove(key)
            self.rebuild()
            self.changed()

    def add(self, action: Action) -> None:
        """+ asks for a key; a reserved one is refused, one of another action of the same window is only moved after a question."""
        key = ask_key(self, _(action.name))
        if key is None:
            return
        if key in RESERVED:
            say_reserved(self, key_name(key))
            return
        keys = self.shortcuts.setdefault(action.key, [])
        if key in keys:
            return
        owner = owner_of(self.shortcuts, key, action.window, action.key)
        if owner is not None:
            if not ask_reassign(self, key_name(key), _(owner.name), _(action.name)):
                return
            self.shortcuts[owner.key].remove(key)
        keys.append(key)
        self.rebuild()
        self.changed()


def _forget(item: QLayoutItem) -> None:
    widget = item.widget()
    if widget is not None:
        widget.hide()
        widget.deleteLater()
