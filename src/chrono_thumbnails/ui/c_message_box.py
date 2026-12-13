# SPDX-License-Identifier: AGPL-3.0-only
#
# CMessageBox, the message box of every Chrono program.
# Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU Affero General Public License version 3 as
# published by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Affero
# General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

"""The message box of every Chrono program, in place of QMessageBox; how to use it is in the CMessageBox README of the shared
code. The Python version of c_message_box.h and c_message_box.cpp: the same version means the same behaviour.

QMessageBox wraps its text at a fixed width whatever the font size, so it never scales with a program's UI scaling. CMessageBox
does, up and down, and is otherwise QMessageBox: the same members, enums, values, signals and static calls, and the same behaviour
of Esc, the close button, the default button, Ctrl+C and the detailed text. It is laid out by the Chrono spacing standard:
QMessageBox's gaps at the nearest multiple of 6 pixels at 100%. A program changes from QMessageBox to CMessageBox by the name
alone.

This file depends on PySide6 alone and is copied unchanged into every Chrono program written in Python. Each program tells
CMessageBox once at start how large a size of 100% is at its UI scaling now, and which icons it draws (setScaling and setIcons).
Without them it draws at 100% with the style's icons."""
import inspect
from collections.abc import Callable
from enum import IntEnum, IntFlag
from typing import ClassVar, overload, override

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QObject, QKeyCombination, QSignalBlocker, QSize, Qt, Signal, SignalInstance, qVersion
from PySide6.QtGui import QAccessible, QAccessibleEvent, QCloseEvent, QFont, QFontMetrics, QGuiApplication, QIcon, QKeyEvent, QKeySequence, QPixmap, QShowEvent
from PySide6.QtWidgets import (QAbstractButton, QApplication, QCheckBox, QDialog, QDialogButtonBox, QFrame, QGridLayout, QLabel, QPushButton,
                               QSizePolicy, QSpacerItem, QStyle, QStyleOptionButton, QTextEdit, QVBoxLayout, QWidget)

# --- Version ------------------------------------------------------------
__version__ = "c_message_box.py 1.0.3"

# --- Version history ----------------------------------------------------
# v1.0.3: Initial release: the Python version of c_message_box.cpp 1.0.3

# Sizes at 100%, scaled with the program. Every gap is QMessageBox's at the nearest multiple of 6, the Chrono spacing standard.
EDGE = 12  # between the box's edge and its contents, on all four sides (Qt 12)
BESIDE_ICON = 18  # between the icon and the text (Qt 19)
WITHOUT_ICON = 24  # left of the text in a box without an icon, inside the edge (Qt 21)
BETWEEN_ROWS = 6  # between the rows; between the buttons and the detailed text (Qt 6)
AROUND_INFORMATIVE = 6  # with the spacing 12 above and below the informative text (Qt 13)
ABOVE_BUTTONS = 24  # between the lowest of the contents and the buttons
ICON_SIZE = 48  # the icon of a kind of box
DETAILS_HEIGHT = 100  # the detailed text, while it is shown
BEYOND_TITLE = 50  # a box is at least as wide as its title and this much, as QMessageBox
ABOUT_ICON_SIZE = 64  # the program's own icon in about()
LARGEST_PART_OF_SCREEN = 0.9

_ACCEPTED = QDialog.DialogCode.Accepted.value
_REJECTED = QDialog.DialogCode.Rejected.value
_FLAG_BITS = 0x00000300  # Default and Escape, which are no buttons


def _show_details_text() -> str:
    return QCoreApplication.translate("QMessageBox", "Show Details...")


def _hide_details_text() -> str:
    return QCoreApplication.translate("QMessageBox", "Hide Details...")


def _alive(thing: QObject | None) -> bool:
    """As a QPointer: false once Qt has deleted it."""
    return thing is not None and shiboken6.isValid(thing)


def _first_key(sequence: QKeySequence) -> int:
    """The key of the sequence's first combination, as QKeySequence's [] gives it (missing from PySide's type stubs)."""
    first: QKeyCombination = getattr(sequence, "__getitem__")(0)
    return first.key().value


def _font_of_class(class_name: str) -> QFont:
    """QApplication.font(className): PySide takes the name as a string, where its type stubs ask for bytes."""
    font_of: Callable[[str], QFont] = getattr(QApplication, "font")
    return font_of(class_name)


def _role_of(role: QDialogButtonBox.ButtonRole) -> int:
    return role.value


class _DetailsButton(QPushButton):
    """Show Details... and Hide Details... in one width, as QMessageBox's, so the buttons never move as it is clicked."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(_show_details_text(), parent)
        self.setAutoDefault(False)

    @override
    def sizeHint(self) -> QSize:
        self.ensurePolished()
        option = QStyleOptionButton()
        self.initStyleOption(option)
        largest = QSize()
        for label in (_show_details_text(), _hide_details_text()):
            setattr(option, "text", label)  # a field of the option that PySide's type stubs leave out
            text_size = self.fontMetrics().size(Qt.TextFlag.TextShowMnemonic.value, label)
            largest = largest.expandedTo(self.style().sizeFromContents(QStyle.ContentsType.CT_PushButton, option, text_size, self))
        return largest


class CMessageBox(QDialog):
    """QMessageBox as a QDialog of our own, which scales with the program both ways."""

    class Icon(IntEnum):
        """The values of QMessageBox's own enum, so that a program's code means the same with either."""
        NoIcon = 0
        Information = 1
        Warning = 2
        Critical = 3
        Question = 4

    class ButtonRole(IntEnum):
        InvalidRole = _role_of(QDialogButtonBox.ButtonRole.InvalidRole)
        AcceptRole = _role_of(QDialogButtonBox.ButtonRole.AcceptRole)
        RejectRole = _role_of(QDialogButtonBox.ButtonRole.RejectRole)
        DestructiveRole = _role_of(QDialogButtonBox.ButtonRole.DestructiveRole)
        ActionRole = _role_of(QDialogButtonBox.ButtonRole.ActionRole)
        HelpRole = _role_of(QDialogButtonBox.ButtonRole.HelpRole)
        YesRole = _role_of(QDialogButtonBox.ButtonRole.YesRole)
        NoRole = _role_of(QDialogButtonBox.ButtonRole.NoRole)
        ResetRole = _role_of(QDialogButtonBox.ButtonRole.ResetRole)
        ApplyRole = _role_of(QDialogButtonBox.ButtonRole.ApplyRole)
        NRoles = _role_of(QDialogButtonBox.ButtonRole.NRoles)

    class StandardButton(IntFlag):
        NoButton = 0x00000000
        Ok = 0x00000400
        Save = 0x00000800
        SaveAll = 0x00001000
        Open = 0x00002000
        Yes = 0x00004000
        YesToAll = 0x00008000
        No = 0x00010000
        NoToAll = 0x00020000
        Abort = 0x00040000
        Retry = 0x00080000
        Ignore = 0x00100000
        Close = 0x00200000
        Cancel = 0x00400000
        Discard = 0x00800000
        Help = 0x01000000
        Apply = 0x02000000
        Reset = 0x04000000
        RestoreDefaults = 0x08000000
        FirstButton = Ok
        LastButton = RestoreDefaults
        YesAll = YesToAll
        NoAll = NoToAll
        Default = 0x00000100
        Escape = 0x00000200
        FlagMask = 0x00000300
        ButtonMask = 0xFFFFFCFF

    class Option(IntFlag):
        DontUseNativeDialog = 0x00000001

    # The width of a box whose text wraps, in pixels at 100%: QMessageBox's. A Chrono addition.
    defaultTextWidth: ClassVar[int] = 500

    buttonClicked = Signal(QAbstractButton)

    _scaling: ClassVar[list[Callable[[int], int]]] = []
    _icons: ClassVar[list[Callable[["CMessageBox.Icon"], QIcon]]] = []

    def __init__(self, icon: "CMessageBox.Icon | QWidget | None" = None, title: str | None = None, text: str = "",
                 buttons: "CMessageBox.StandardButton" = StandardButton.NoButton, parent: QWidget | None = None,
                 flags: Qt.WindowType = Qt.WindowType.Dialog | Qt.WindowType.MSWindowsFixedSizeDialogHint) -> None:
        """As QMessageBox's two forms: CMessageBox(parent), or CMessageBox(icon, title, text, buttons, parent, flags)."""
        if isinstance(icon, QWidget):
            parent, icon = icon, None
        super().__init__(parent, Qt.WindowType.MSWindowsFixedSizeDialogHint | Qt.WindowType.WindowTitleHint
                         | Qt.WindowType.WindowSystemMenuHint | Qt.WindowType.WindowCloseButtonHint)
        self._icon = CMessageBox.Icon.NoIcon
        self._custom_pixmap = QPixmap()
        self._text_width = CMessageBox.defaultTextWidth
        self._options = CMessageBox.Option(0)
        self._auto_add_ok_button = True
        self._grid: QGridLayout | None = None
        self._icon_label = QLabel(self)
        self._text = QLabel(self)
        self._informative = QLabel(self)
        self._buttons = QDialogButtonBox(self)
        self._custom_buttons: list[QAbstractButton] = []
        self._default: QPushButton | None = None
        self._escape: QAbstractButton | None = None
        self._clicked: QAbstractButton | None = None
        self._check_box: QCheckBox | None = None
        self._details_button: QPushButton | None = None
        self._details: QWidget | None = None
        self._details_text: QTextEdit | None = None
        self._open_connection: tuple[SignalInstance, Callable[..., object]] | None = None
        self.setModal(True)
        # Qt's own names, so that what finds the parts of a QMessageBox finds them here too.
        self._icon_label.setObjectName("qt_msgboxex_icon_label")
        self._text.setObjectName("qt_msgbox_label")
        self._informative.setObjectName("qt_msgbox_informativelabel")
        self._buttons.setObjectName("qt_msgbox_buttonbox")
        selectable = self._style_interaction_flags()
        for label in (self._text, self._informative):
            label.setTextFormat(Qt.TextFormat.AutoText)
            label.setTextInteractionFlags(selectable)
            label.setOpenExternalLinks(True)
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._informative.hide()
        self._icon_label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._icon_label.hide()
        self._buttons.setCenterButtons(self.style().styleHint(QStyle.StyleHint.SH_MessageBox_CenterButtons, None, self) != 0)
        self._buttons.clicked.connect(self._button_pressed)
        if title is not None:
            self.setWindowFlags(flags | Qt.WindowType.MSWindowsFixedSizeDialogHint | Qt.WindowType.WindowTitleHint
                                | Qt.WindowType.WindowSystemMenuHint | Qt.WindowType.WindowCloseButtonHint)
            self.setWindowTitle(title)
            self.setIcon(CMessageBox.Icon(int(icon)) if icon is not None else CMessageBox.Icon.NoIcon)
            self.setText(text)
            if buttons != CMessageBox.StandardButton.NoButton:
                self.setStandardButtons(buttons)

    # --- Each program, once at start ----------------------------------------

    @staticmethod
    def setScaling(scaled: Callable[[int], int]) -> None:
        """How large a size of 100% is at the program's UI scaling now."""
        CMessageBox._scaling[:] = [scaled]

    @staticmethod
    def setIcons(icons: "Callable[[CMessageBox.Icon], QIcon]") -> None:
        """The program's own icon for each kind of box."""
        CMessageBox._icons[:] = [icons]

    @staticmethod
    def _scaled(pixels_at_full_size: int) -> int:
        return CMessageBox._scaling[0](pixels_at_full_size) if CMessageBox._scaling else pixels_at_full_size

    @staticmethod
    def _icon_for(icon: "CMessageBox.Icon", device_pixel_ratio: float) -> QPixmap:
        if icon == CMessageBox.Icon.NoIcon:
            return QPixmap()
        picture = CMessageBox._icons[0](icon) if CMessageBox._icons else QIcon()
        if picture.isNull():
            pictures = {CMessageBox.Icon.Information: QStyle.StandardPixmap.SP_MessageBoxInformation,
                        CMessageBox.Icon.Warning: QStyle.StandardPixmap.SP_MessageBoxWarning,
                        CMessageBox.Icon.Critical: QStyle.StandardPixmap.SP_MessageBoxCritical,
                        CMessageBox.Icon.Question: QStyle.StandardPixmap.SP_MessageBoxQuestion}
            picture = QApplication.style().standardIcon(pictures[icon])
        side = CMessageBox._scaled(ICON_SIZE)
        return picture.pixmap(QSize(side, side), device_pixel_ratio)

    def _style_interaction_flags(self) -> Qt.TextInteractionFlag:
        return Qt.TextInteractionFlag(self.style().styleHint(QStyle.StyleHint.SH_MessageBox_TextInteractionFlags, None, self))

    # --- Buttons --------------------------------------------------------------

    @staticmethod
    def _qt_button(which: "CMessageBox.StandardButton | int") -> QDialogButtonBox.StandardButton:
        return QDialogButtonBox.StandardButton(int(which) & ~_FLAG_BITS & 0xFFFFFFFF)

    @overload
    def addButton(self, button: QAbstractButton, role: "CMessageBox.ButtonRole", /) -> None: ...

    @overload
    def addButton(self, button: str, role: "CMessageBox.ButtonRole", /) -> QPushButton: ...

    @overload
    def addButton(self, button: "CMessageBox.StandardButton", /) -> QPushButton | None: ...

    def addButton(self, button: "QAbstractButton | str | CMessageBox.StandardButton",
                  role: "CMessageBox.ButtonRole | None" = None, /) -> QPushButton | None:
        if isinstance(button, CMessageBox.StandardButton):
            push_button = self._buttons.addButton(self._qt_button(button))
            if push_button is not None:
                self._auto_add_ok_button = False
                self._refit_when_shown()
            return push_button
        given_role = role if role is not None else CMessageBox.ButtonRole.InvalidRole
        if isinstance(button, str):
            made = QPushButton(button)
            self._add_own_button(made, given_role)
            return made
        self._add_own_button(button, given_role)
        return None

    def _add_own_button(self, button: QAbstractButton, role: "CMessageBox.ButtonRole") -> None:
        self.removeButton(button)
        # As QMessageBox: a button without words gets the words of its role's standard button, or is not added.
        if not button.text():
            standard = self._standard_button_for_role(role)
            if standard != QDialogButtonBox.StandardButton.NoButton:
                words_of = QDialogButtonBox(standard)
                button.setText(words_of.buttons()[0].text())
            if not button.text():
                print(f"CMessageBox: cannot add {button} without title")
                return
        self._buttons.addButton(button, QDialogButtonBox.ButtonRole(int(role)))
        self._custom_buttons.append(button)
        self._auto_add_ok_button = False
        self._refit_when_shown()

    @staticmethod
    def _standard_button_for_role(role: "CMessageBox.ButtonRole") -> QDialogButtonBox.StandardButton:
        """The standard button whose words a button without words gets, by its role, as QMessageBox gives them."""
        words = {CMessageBox.ButtonRole.AcceptRole: QDialogButtonBox.StandardButton.Ok,
                 CMessageBox.ButtonRole.RejectRole: QDialogButtonBox.StandardButton.Cancel,
                 CMessageBox.ButtonRole.DestructiveRole: QDialogButtonBox.StandardButton.Discard,
                 CMessageBox.ButtonRole.HelpRole: QDialogButtonBox.StandardButton.Help,
                 CMessageBox.ButtonRole.ApplyRole: QDialogButtonBox.StandardButton.Apply,
                 CMessageBox.ButtonRole.YesRole: QDialogButtonBox.StandardButton.Yes,
                 CMessageBox.ButtonRole.NoRole: QDialogButtonBox.StandardButton.No,
                 CMessageBox.ButtonRole.ResetRole: QDialogButtonBox.StandardButton.Reset}
        return words.get(role, QDialogButtonBox.StandardButton.NoButton)

    def removeButton(self, button: QAbstractButton) -> None:
        if button in self._custom_buttons:
            self._custom_buttons.remove(button)
        if self._escape is button:
            self._escape = None
        if self._default is button:
            self._default = None
        self._buttons.removeButton(button)
        self._refit_when_shown()

    def buttons(self) -> list[QAbstractButton]:
        return self._buttons.buttons()

    def buttonRole(self, button: QAbstractButton) -> "CMessageBox.ButtonRole":
        return CMessageBox.ButtonRole(self._buttons.buttonRole(button).value)

    def setStandardButtons(self, buttons: "CMessageBox.StandardButton") -> None:
        self._buttons.setStandardButtons(self._qt_button(buttons))
        # The buttons that went with the old standard buttons are gone; the ones of one's own stay.
        self._custom_buttons = [each for each in self._custom_buttons if _alive(each)]
        self._auto_add_ok_button = False
        self._refit_when_shown()

    def standardButtons(self) -> "CMessageBox.StandardButton":
        return CMessageBox.StandardButton(self._buttons.standardButtons().value)

    def standardButton(self, button: QAbstractButton | None) -> "CMessageBox.StandardButton":
        if button is None:
            return CMessageBox.StandardButton.NoButton
        return CMessageBox.StandardButton(self._buttons.standardButton(button).value)

    def button(self, which: "CMessageBox.StandardButton") -> QPushButton | None:
        return self._buttons.button(self._qt_button(which))

    def defaultButton(self) -> QPushButton | None:
        return self._default if _alive(self._default) else None

    def setDefaultButton(self, button: "QPushButton | CMessageBox.StandardButton | None") -> None:
        chosen = self.button(button) if isinstance(button, CMessageBox.StandardButton) else button
        if chosen is None or chosen not in self._buttons.buttons():
            return
        self._default = chosen
        chosen.setDefault(True)
        chosen.setFocus()

    def escapeButton(self) -> QAbstractButton | None:
        return self._escape if _alive(self._escape) else None

    def setEscapeButton(self, button: "QAbstractButton | CMessageBox.StandardButton | None") -> None:
        chosen = self.button(button) if isinstance(button, CMessageBox.StandardButton) else button
        if chosen is None or chosen in self._buttons.buttons():
            self._escape = chosen

    def clickedButton(self) -> QAbstractButton | None:
        return self._clicked if _alive(self._clicked) else None

    def _detected_escape_button(self) -> QAbstractButton | None:
        """As QMessageBox finds it: the one given; else Cancel; else the only button; else, of two buttons with Show Details among
        them, the other; else the only button that rejects; else the only button that says no."""
        given = self.escapeButton()
        if given is not None:
            return given
        cancel = self._buttons.button(QDialogButtonBox.StandardButton.Cancel)
        if cancel is not None:
            return cancel
        every = self._buttons.buttons()
        if len(every) == 1:
            return every[0]
        details = self._details_button if _alive(self._details_button) else None
        if len(every) == 2 and details is not None:
            return every[-1] if every[0] is details else every[0]
        for role in (QDialogButtonBox.ButtonRole.RejectRole, QDialogButtonBox.ButtonRole.NoRole):
            found = [each for each in every if self._buttons.buttonRole(each) == role]
            if len(found) == 1:
                return found[0]
        return None

    def _dialog_code(self, result: int) -> int:
        """QDialog's Accepted or Rejected for the button clicked, by its role; else the result, as QDialog has it."""
        clicked = self.clickedButton()
        if clicked is not None:
            role = self.buttonRole(clicked)
            if role in (CMessageBox.ButtonRole.AcceptRole, CMessageBox.ButtonRole.YesRole):
                return _ACCEPTED
            if role in (CMessageBox.ButtonRole.RejectRole, CMessageBox.ButtonRole.NoRole):
                return _REJECTED
        return result

    def _return_code(self, button: QAbstractButton) -> int:
        """As QMessageBox: a standard button gives its value; a button of one's own its place among them and 2, out of the way of
        QDialog's Rejected and Accepted; a button not in the box -1."""
        which = self.standardButton(button)
        if which != CMessageBox.StandardButton.NoButton:
            return int(which)
        if button in self._custom_buttons:
            return _ACCEPTED + self._custom_buttons.index(button) + 1
        return -1

    def _button_pressed(self, button: QAbstractButton) -> None:
        if button is self._details_button:
            self._toggle_details()
            return
        self._clicked = button
        self.buttonClicked.emit(button)
        if shiboken6.isValid(self):
            self.done(self._return_code(button))

    # --- Text and icon --------------------------------------------------------

    def text(self) -> str:
        return self._text.text()

    def setText(self, text: str) -> None:
        self._text.setText(text)
        self._refit_when_shown()

    def icon(self) -> "CMessageBox.Icon":
        return self._icon

    def setIcon(self, icon: "CMessageBox.Icon") -> None:
        self._icon = icon
        self._custom_pixmap = QPixmap()
        self._icon_label.setVisible(icon != CMessageBox.Icon.NoIcon)
        self._refit_when_shown()

    def iconPixmap(self) -> QPixmap:
        """As QMessageBox, also before the box is shown: the picture of one's own, else the icon of the kind of box."""
        return self._icon_for(self._icon, self.devicePixelRatioF()) if self._custom_pixmap.isNull() else self._custom_pixmap

    def setIconPixmap(self, pixmap: QPixmap) -> None:
        """A picture of one's own, drawn as it is given: QMessageBox's icon becomes none."""
        self._icon = CMessageBox.Icon.NoIcon
        self._custom_pixmap = pixmap
        self._icon_label.setVisible(not pixmap.isNull())
        self._refit_when_shown()

    def textFormat(self) -> Qt.TextFormat:
        return self._text.textFormat()

    def setTextFormat(self, text_format: Qt.TextFormat) -> None:
        self._text.setTextFormat(text_format)
        self._informative.setTextFormat(text_format)
        self._refit_when_shown()

    def setTextInteractionFlags(self, flags: Qt.TextInteractionFlag) -> None:
        """As QMessageBox: the text only; the informative text keeps the style's."""
        self._text.setTextInteractionFlags(flags)

    def textInteractionFlags(self) -> Qt.TextInteractionFlag:
        return self._text.textInteractionFlags()

    def setInformativeText(self, text: str) -> None:
        self._informative.setText(text)
        self._informative.setVisible(bool(text))
        self._refit_when_shown()

    def informativeText(self) -> str:
        return self._informative.text()

    def setDetailedText(self, text: str) -> None:
        if not text:
            if _alive(self._details_button) and self._details_button is not None:
                self._buttons.removeButton(self._details_button)
                shiboken6.delete(self._details_button)
            self._details_button = None
            if self._details is not None:
                shiboken6.delete(self._details)
                self._details = None
                self._details_text = None
            self._refit_when_shown()
            return
        if self._details is None or self._details_text is None:
            # As QMessageBox: under the buttons, a line and the text below it, hidden until Show Details is clicked.
            details = QWidget(self)
            rows = QVBoxLayout(details)
            rows.setContentsMargins(0, 0, 0, 0)
            line = QFrame(details)
            line.setFrameShape(QFrame.Shape.HLine)
            line.setFrameShadow(QFrame.Shadow.Sunken)
            rows.addWidget(line)
            details_text = QTextEdit(details)
            details_text.setReadOnly(True)
            details_text.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            rows.addWidget(details_text)
            details.hide()
            self._details, self._details_text = details, details_text
            self._details_button = _DetailsButton()
            self._buttons.addButton(self._details_button, QDialogButtonBox.ButtonRole.ActionRole)
        self._details_text.setPlainText(text)
        self._refit_when_shown()

    def detailedText(self) -> str:
        return self._details_text.toPlainText() if self._details_text is not None else ""

    def _toggle_details(self) -> None:
        if self._details is None or self._details_button is None or not _alive(self._details_button):
            return
        show = self._details.isHidden()
        self._details.setVisible(show)
        self._details_button.setText(_hide_details_text() if show else _show_details_text())
        self._refit_when_shown()

    def setCheckBox(self, check_box: QCheckBox | None) -> None:
        """The box takes the check box; the one before goes, deleted when the box owned it."""
        current = self.checkBox()
        if check_box is current:
            return
        if current is not None:
            current.hide()
            if self._grid is not None:
                self._grid.removeWidget(current)
            if current.parentWidget() is self:
                current.setParent(None)
                current.deleteLater()
        self._check_box = check_box
        if check_box is not None:
            policy = check_box.sizePolicy()
            policy.setHorizontalPolicy(QSizePolicy.Policy.MinimumExpanding)
            check_box.setSizePolicy(policy)
            check_box.setParent(self)
            check_box.show()
        self._refit_when_shown()

    def checkBox(self) -> QCheckBox | None:
        return self._check_box if _alive(self._check_box) else None

    def setOption(self, option: "CMessageBox.Option", on: bool = True) -> None:
        self._options = self._options | option if on else self._options & ~option

    def testOption(self, option: "CMessageBox.Option") -> bool:
        return bool(self._options & option)

    def setOptions(self, options: "CMessageBox.Option") -> None:
        self._options = options

    def options(self) -> "CMessageBox.Option":
        return self._options

    def setTextWidth(self, pixels_at_full_size: int) -> None:
        """The width of a box whose text wraps, in pixels at 100%, scaled with the program. A Chrono addition."""
        self._text_width = max(1, pixels_at_full_size)
        self._refit_when_shown()

    def textWidth(self) -> int:
        return self._text_width

    # --- Showing and closing --------------------------------------------------

    @overload
    def open(self) -> None: ...

    @overload
    def open(self, slot: Callable[..., object], /) -> None: ...

    @overload
    def open(self, receiver: QObject, member: str, /) -> None: ...

    @override
    def open(self, slot: Callable[..., object] | QObject | None = None, member: str | None = None, /) -> None:
        """Opens the box window-modal: the slot is called with the button clicked when its first parameter takes a button, else
        when the box closes; disconnected again as the box closes. A receiver and the name of its method do the same."""
        if isinstance(slot, QObject) and member is not None:
            found = getattr(slot, member.split("(")[0].lstrip("0123456789"), None)
            slot = found if callable(found) else None
        if callable(slot):
            signal = self.buttonClicked if self._takes_button(slot) else self.finished
            signal.connect(slot)
            self._open_connection = (signal, slot)
        super().open()

    @staticmethod
    def _takes_button(slot: Callable[..., object]) -> bool:
        try:
            parameters = list(inspect.signature(slot).parameters.values())
        except (TypeError, ValueError):
            return False
        if not parameters:
            return False
        first = parameters[0].annotation
        return (isinstance(first, type) and issubclass(first, QAbstractButton)) or (isinstance(first, str) and "Button" in first)

    @override
    def exec(self) -> int:
        """The standard button clicked; a button of one's own its place among them and 2 (see clickedButton)."""
        return super().exec()

    @override
    def done(self, arg__1: int, /) -> None:
        """As QMessageBox: closed (and deleted when asked) as QDialog closes, then accepted or rejected by the role of the button
        clicked, then finished with the button's code."""
        result = arg__1
        blocker = QSignalBlocker(self)
        super().done(result)
        if not shiboken6.isValid(self):
            return
        blocker.unblock()
        code = self._dialog_code(result)
        if code == _ACCEPTED:
            self.accepted.emit()
        elif code == _REJECTED:
            self.rejected.emit()
        if not shiboken6.isValid(self):
            return
        self.finished.emit(result)
        if not shiboken6.isValid(self):
            return
        if self._open_connection is not None:
            signal, slot = self._open_connection
            signal.disconnect(slot)
        self._open_connection = None

    @override
    def showEvent(self, arg__1: QShowEvent, /) -> None:
        # As QMessageBox: a box asked for no buttons gets Ok, also when it has Show Details.
        if self._auto_add_ok_button:
            self.addButton(CMessageBox.StandardButton.Ok)
        self._clicked = None
        self._fit()
        super().showEvent(arg__1)
        default = self.defaultButton()
        if default is not None:
            default.setFocus()
        QAccessible.updateAccessibility(QAccessibleEvent(self, QAccessible.Event.Alert))

    @override
    def closeEvent(self, arg__1: QCloseEvent, /) -> None:
        # As QMessageBox: the close button stands for the escape button; without one the box stays open.
        escape = self._detected_escape_button()
        if escape is None:
            arg__1.ignore()
            return
        super().closeEvent(arg__1)
        if self.clickedButton() is None:
            self._clicked = escape
            self.setResult(self._return_code(escape))

    @override
    def keyPressEvent(self, arg__1: QKeyEvent, /) -> None:
        event = arg__1
        if event.matches(QKeySequence.StandardKey.Cancel):
            escape = self._detected_escape_button()
            if escape is not None:
                escape.click()
            return
        # As QMessageBox: Ctrl+C and Ctrl+A in the detailed text while it shows.
        if self._details is not None and self._details_text is not None and self._details.isVisible():
            if event.matches(QKeySequence.StandardKey.Copy) and self._details_text.textCursor().hasSelection():
                self._details_text.copy()
                return
            if event.matches(QKeySequence.StandardKey.SelectAll):
                self._details_text.selectAll()
                return
        if event.matches(QKeySequence.StandardKey.Copy) and not self._text.hasSelectedText() and not self._informative.hasSelectedText():
            QGuiApplication.clipboard().setText(self._copied_text())
            return
        # As QMessageBox: a button's letter clicks it without Alt.
        held = event.modifiers() & (Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ControlModifier
                                    | Qt.KeyboardModifier.MetaModifier)
        if held == Qt.KeyboardModifier.NoModifier:
            key = event.key() & ~Qt.KeyboardModifier.KeyboardModifierMask.value
            if key != 0:
                for each in self._buttons.buttons():
                    shortcut = each.shortcut()
                    if not shortcut.isEmpty() and key == _first_key(shortcut):
                        each.animateClick()
                        return
        super().keyPressEvent(event)

    def _copied_text(self) -> str:
        """The whole box as QMessageBox puts it on the clipboard."""
        separator = "---------------------------\n"
        copied = separator + self.windowTitle() + "\n" + separator
        copied += self._text.text() + "\n" + separator
        if self._informative.text():
            copied += self._informative.text() + "\n" + separator
        copied += "".join(each.text() + "   " for each in self._buttons.buttons())
        copied += "\n" + separator
        if self._details_text is not None:
            copied += self._details_text.toPlainText() + "\n" + separator
        return copied

    @override
    def event(self, arg__1: QEvent, /) -> bool:
        if (arg__1.type() == QEvent.Type.LanguageChange and self._details_button is not None and _alive(self._details_button)
                and self._details is not None):
            self._details_button.setText(_show_details_text() if self._details.isHidden() else _hide_details_text())
        return super().event(arg__1)

    @override
    def changeEvent(self, arg__1: QEvent, /) -> None:
        # As QMessageBox: another style brings its own text interaction and button placing. Another scaling comes with another font:
        # every size again.
        kind = arg__1.type()
        if kind == QEvent.Type.StyleChange:
            flags = self._style_interaction_flags()
            self._text.setTextInteractionFlags(flags)
            self._informative.setTextInteractionFlags(flags)
            self._buttons.setCenterButtons(self.style().styleHint(QStyle.StyleHint.SH_MessageBox_CenterButtons, None, self) != 0)
        if kind in (QEvent.Type.StyleChange, QEvent.Type.FontChange, QEvent.Type.ApplicationFontChange):
            self._refit_when_shown()
        super().changeEvent(arg__1)

    # --- Size -----------------------------------------------------------------

    def _refit_when_shown(self) -> None:
        if self.isVisible():
            self._fit()

    def _lay_out(self) -> QGridLayout:
        """The icon left over two rows and the text beside it, below the text the informative text and the check box; then the
        buttons and the detailed text over the full width; every gap by the spacing standard."""
        if not self._custom_pixmap.isNull():
            self._icon_label.setPixmap(self._custom_pixmap)
        elif self._icon != CMessageBox.Icon.NoIcon:
            self._icon_label.setPixmap(self._icon_for(self._icon, self.devicePixelRatioF()))
        else:
            self._icon_label.setPixmap(QPixmap())
        has_icon = not self._icon_label.pixmap().isNull()
        has_informative = bool(self._informative.text())
        if self._grid is not None:
            shiboken6.delete(self._grid)
        grid = QGridLayout(self)
        self._grid = grid
        margin = self._scaled(EDGE)
        grid.setContentsMargins(margin, margin, margin, margin)
        grid.setHorizontalSpacing(0)
        grid.setVerticalSpacing(self._scaled(BETWEEN_ROWS))
        # The box sets its own size, from its contents and the program's scaling (_fit).
        grid.setSizeConstraint(QGridLayout.SizeConstraint.SetNoConstraint)
        if has_icon:
            grid.addWidget(self._icon_label, 0, 0, 2, 1, Qt.AlignmentFlag.AlignTop)
        self._icon_label.setVisible(has_icon)
        # The room left of the text: beside the icon, or inside the edge without one.
        grid.addItem(QSpacerItem(self._scaled(BESIDE_ICON if has_icon else WITHOUT_ICON), 0, QSizePolicy.Policy.Fixed,
                                 QSizePolicy.Policy.Fixed), 0, 1 if has_icon else 0)
        text_column = 2 if has_icon else 1
        grid.addWidget(self._text, 0, text_column)
        row = 1
        if has_informative:
            around = self._scaled(AROUND_INFORMATIVE)
            self._informative.setContentsMargins(0, around, 0, around)
            grid.addWidget(self._informative, row, text_column)
            row += 1
        self._informative.setVisible(has_informative)
        check_box = self.checkBox()
        if check_box is not None:
            grid.addWidget(check_box, row, text_column, 1, 1, Qt.AlignmentFlag.AlignLeft)
            row += 1
        grid.addWidget(self._buttons, max(row, 2) if has_icon else row, 0, 1, grid.columnCount())
        if self._details is not None and self._details_text is not None:
            details_rows = self._details.layout()
            if details_rows is not None:
                details_rows.setSpacing(self._scaled(BETWEEN_ROWS))
            self._details_text.setFixedHeight(self._scaled(DETAILS_HEIGHT))
            grid.addWidget(self._details, grid.rowCount(), 0, 1, grid.columnCount())
        return grid

    def _fit(self) -> None:
        """Every size from the program's scaling now; wrapped as QMessageBox wraps; the box as large as its contents."""
        grid = self._lay_out()
        self._buttons.setContentsMargins(0, 0, 0, 0)

        # Wrapped as QMessageBox wraps, at the program's scaling: the text on one line while the box stays within the text width,
        # else wrapped and the box that wide; the informative text always wrapped, never widening the box beyond its longest word.
        # Never wider than 90% of the screen.
        shown_on = self.screen()
        screen_width = shown_on.availableGeometry().width() if shown_on is not None else self._scaled(self._text_width)
        largest = max(1, int(screen_width * LARGEST_PART_OF_SCREEN))
        soft_limit = min(self._scaled(self._text_width), largest)
        informative = bool(self._informative.text())
        self._informative.setWordWrap(True)
        self._text.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        if informative:
            self._informative.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self._text.setWordWrap(False)
        width = self._layout_minimum_width(grid)
        if informative:
            self._informative.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        if width > soft_limit:
            self._text.setWordWrap(True)
            width = min(max(soft_limit, self._layout_minimum_width(grid)), largest)
        if informative:
            self._text.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
            policy = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)
            policy.setHeightForWidth(True)
            self._informative.setSizePolicy(policy)
            width = min(max(width, self._layout_minimum_width(grid)), largest)
            policy.setHeightForWidth(self._text.wordWrap())
            self._text.setSizePolicy(policy)
        # At least as wide as the title, as QMessageBox is.
        title_font = QFontMetrics(_font_of_class("QMdiSubWindowTitleBar"))
        width = max(width, min(title_font.horizontalAdvance(self.windowTitle()) + self._scaled(BEYOND_TITLE), largest))
        self._place_at(grid, width)

        # The spacing standard: 24 pixels between the lowest of the contents and the buttons, measured, whichever part is lowest; a
        # text's own margin below it counts as room.
        lowest = -1
        buttons_top = self._buttons.geometry().top()
        for part in (self._icon_label, self._text, self._informative, self.checkBox()):
            if part is not None and part.isVisibleTo(self) and part.geometry().bottom() < buttons_top:
                lowest = max(lowest, part.geometry().bottom() - part.contentsMargins().bottom())
        if lowest >= 0:
            gap = buttons_top - lowest - 1
            self._buttons.setContentsMargins(0, max(0, self._scaled(ABOVE_BUTTONS) - gap), 0, 0)
            self._place_at(grid, width)

    def _place_at(self, grid: QGridLayout, width: int) -> None:
        """The box this wide, as high as its contents need, every part in its place."""
        grid.invalidate()
        grid.activate()
        height = grid.totalHeightForWidth(width) if grid.hasHeightForWidth() else grid.totalMinimumSize().height()
        self.setFixedSize(width, height)
        grid.setGeometry(self.rect())

    @staticmethod
    def _layout_minimum_width(grid: QGridLayout) -> int:
        """The width the box needs at least, with its contents as they are set now."""
        grid.invalidate()
        grid.activate()
        return grid.totalMinimumSize().width()

    # --- Static calls ---------------------------------------------------------

    @staticmethod
    def _ask(icon: "CMessageBox.Icon", parent: QWidget | None, title: str, text: str, buttons: "CMessageBox.StandardButton",
             default_button: "CMessageBox.StandardButton") -> "CMessageBox.StandardButton":
        box = CMessageBox(icon, title, text, CMessageBox.StandardButton.NoButton, parent)
        try:
            # As QMessageBox: each standard button in the order of their values; the default the one given, or without one the
            # first that accepts.
            mask = int(CMessageBox.StandardButton.FirstButton)
            while mask <= int(CMessageBox.StandardButton.LastButton):
                if int(buttons) & mask:
                    added = box.addButton(CMessageBox.StandardButton(mask))
                    if added is not None and box.defaultButton() is None:
                        no_default = default_button == CMessageBox.StandardButton.NoButton
                        if ((no_default and box.buttonRole(added) == CMessageBox.ButtonRole.AcceptRole)
                                or (not no_default and mask == int(default_button))):
                            box.setDefaultButton(added)
                mask <<= 1
            if box.exec() == -1:
                return CMessageBox.StandardButton.Cancel
            return box.standardButton(box.clickedButton())
        finally:
            box.deleteLater()

    @staticmethod
    def information(parent: QWidget | None, title: str, text: str,
                    buttons: "CMessageBox.StandardButton" = StandardButton.Ok,
                    defaultButton: "CMessageBox.StandardButton" = StandardButton.NoButton) -> "CMessageBox.StandardButton":
        return CMessageBox._ask(CMessageBox.Icon.Information, parent, title, text, buttons, defaultButton)

    @staticmethod
    def question(parent: QWidget | None, title: str, text: str,
                 buttons: "CMessageBox.StandardButton" = StandardButton.Yes | StandardButton.No,
                 defaultButton: "CMessageBox.StandardButton" = StandardButton.NoButton) -> "CMessageBox.StandardButton":
        return CMessageBox._ask(CMessageBox.Icon.Question, parent, title, text, buttons, defaultButton)

    @staticmethod
    def warning(parent: QWidget | None, title: str, text: str,
                buttons: "CMessageBox.StandardButton" = StandardButton.Ok,
                defaultButton: "CMessageBox.StandardButton" = StandardButton.NoButton) -> "CMessageBox.StandardButton":
        return CMessageBox._ask(CMessageBox.Icon.Warning, parent, title, text, buttons, defaultButton)

    @staticmethod
    def critical(parent: QWidget | None, title: str, text: str,
                 buttons: "CMessageBox.StandardButton" = StandardButton.Ok,
                 defaultButton: "CMessageBox.StandardButton" = StandardButton.NoButton) -> "CMessageBox.StandardButton":
        return CMessageBox._ask(CMessageBox.Icon.Critical, parent, title, text, buttons, defaultButton)

    @staticmethod
    def about(parent: QWidget | None, title: str, text: str) -> None:
        """As QMessageBox: the program's own icon, at most 64 pixels at 100%, or none; and Ok."""
        box = CMessageBox(CMessageBox.Icon.Information, title, text, CMessageBox.StandardButton.NoButton, parent)
        try:
            program_icon = box.windowIcon()
            side = CMessageBox._scaled(ABOUT_ICON_SIZE)
            box.setIconPixmap(program_icon.pixmap(program_icon.actualSize(QSize(side, side)), box.devicePixelRatioF()))
            box.exec()
        finally:
            box.deleteLater()

    @staticmethod
    def aboutQt(parent: QWidget | None, title: str = "") -> None:
        """Qt's own box about Qt, as a CMessageBox: Qt's own words, so that Qt's translations of them hold, and Qt's logo."""
        caption = QCoreApplication.translate("QMessageBox", "<h3>About Qt</h3><p>This program uses Qt version %1.</p>").replace(
            "%1", qVersion())
        about = QCoreApplication.translate(
            "QMessageBox",
            "<p>Qt is a C++ toolkit for cross-platform application development.</p>"
            "<p>Qt provides single-source portability across all major desktop operating systems. It is also available "
            "for embedded Linux and other embedded and mobile operating systems.</p>"
            "<p>Qt is available under multiple licensing options designed to accommodate the needs of our various "
            "users.</p>"
            "<p>Qt licensed under our commercial license agreement is appropriate for development of "
            "proprietary/commercial software where you do not want to share any source code with third parties or "
            "otherwise cannot comply with the terms of GNU (L)GPL.</p>"
            "<p>Qt licensed under GNU (L)GPL is appropriate for the development of Qt&nbsp;applications provided you can "
            "comply with the terms and conditions of the respective licenses.</p>"
            "<p>Please see <a href=\"https://%2/\">%2</a> for an overview of Qt licensing.</p>"
            "<p>Copyright (C) The Qt Company Ltd. and other contributors.</p>"
            "<p>Qt and the Qt logo are trademarks of The Qt Company Ltd.</p>"
            "<p>Qt is The Qt Company Ltd. product developed as an open source project. See "
            "<a href=\"https://%3/\">%3</a> for more information.</p>").replace("%2", "qt.io/licensing").replace("%3", "qt.io")
        box = CMessageBox(parent)
        try:
            box.setWindowTitle(title if title else QCoreApplication.translate("QMessageBox", "About Qt"))
            box.setText(caption)
            box.setInformativeText(about)
            logo = QIcon(":/qt-project.org/qmessagebox/images/qtlogo-64.png")
            side = CMessageBox._scaled(ABOUT_ICON_SIZE)
            if not logo.isNull():
                box.setIconPixmap(logo.pixmap(QSize(side, side), box.devicePixelRatioF()))
            box.exec()
        finally:
            box.deleteLater()

    @staticmethod
    def standardIcon(icon: "CMessageBox.Icon") -> QPixmap:
        """The icon of a kind of box as it is drawn now: the program's own, at the program's scaling."""
        application = QGuiApplication.instance()
        ratio = application.devicePixelRatio() if isinstance(application, QGuiApplication) else 1.0
        return CMessageBox._icon_for(icon, ratio)
