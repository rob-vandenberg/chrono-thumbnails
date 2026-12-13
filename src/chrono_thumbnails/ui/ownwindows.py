"""Every window the program opens is its own (decision D-017): a colour, a font, a file or a folder is asked for in a window
Qt draws from the program's own palette, never in one the desktop draws in its own colours. One place decides that, so a window
added later cannot slip back to the desktop's own by accident."""
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import override

from PySide6.QtCore import QMargins, QPoint, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon
from PySide6.QtWidgets import (QCheckBox, QComboBox, QColorDialog, QDialog, QDialogButtonBox, QFileDialog, QFontDialog, QGridLayout,
                               QHBoxLayout, QInputDialog, QLabel, QListView, QPushButton, QStyle, QVBoxLayout, QWidget)
from chrono_thumbnails.core.language import N_, _
from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.ui.colours import button_icon
from chrono_thumbnails.ui.programscale import scaled_size, when_scaled
from chrono_thumbnails.ui.scaledsizes import set_scaled_fixed_width, set_scaled_margins, set_scaled_spacing
from chrono_thumbnails.ui.exactfont import hide_exact_fonts
from chrono_thumbnails.ui.popupplace import keep_inside
from chrono_thumbnails.ui.themeicons import OwnFileIcons, theme_icon
from chrono_thumbnails.ui.windowplace import fixed_dialog, remember_place

# --- Version ------------------------------------------------------------
__version__ = "ownwindows.py 3.1.154"

# --- Version history ----------------------------------------------------
# v3.1.154: Every message box a CMessageBox, which scales with the program; use_own_message_boxes() at the start (D-038)
# v3.1.146: choose(), a question with buttons at the left and at the right edge; in_system_order(), buttons in the system's order (D-037)
# v3.0.140: The file windows show the program's own icons of folders, files and drives (D-036)
# v3.0.134: The list stays inside its window (the owner)
# v3.0.132: One _text_answer and _folder_window; a comment on where the list opens (D-034)
# v3.0.130: The file, font and Add URL windows remember their size and place, each under its own key; the colour and text windows
#           and every message are dialog boxes of a fixed size, centred on the main window; the one font window hides the
#           copies of the UI scaling (D-034)
# v2.0.125: A file window shows only the name of a file type, and can be made narrow on Windows too (the owner)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.104: A file window can be made narrower than its list of file types (the owner)
# v1.0.76: The Add Folders window asks about the subfolders itself (D-018 item 16)
# v1.0.75: Initial: the colour, font, file and folder windows of the program itself (D-017)

QUESTION_TEXT_WIDTH = 360  # pixels at 100 %: the words of a question made by choose() wrap at this width
QUESTION_EDGE = 12  # pixels at 100 %, around a question (APPLICATION-REQUIREMENTS 2.5)
QUESTION_BESIDE_ICON = 12
QUESTION_ABOVE_BUTTONS = 24
QUESTION_BETWEEN_BUTTONS = 6
PICTURES = N_("Pictures (*.png *.jpg *.jpeg *.bmp *.webp);;All files (*)")
WIDER = 1.5  # a window that asks for text opens half again as wide as it needs, so a name or a web address fits (D-017)


def _wider(dialog: QDialog) -> QSize:
    """Half again as wide as the width the window would take by itself."""
    needed = dialog.sizeHint()
    return QSize(int(needed.width() * WIDER), needed.height())


def own_window(parent: QWidget | None) -> QWidget | None:
    """The window a dialog hangs from: the window the widget stands in, never the widget itself. A widget may carry a style
    sheet of its own — a colour button carries the colour it shows — and a style sheet reaches everything below it, so a window
    that hung from such a widget would be painted in that colour (D-017)."""
    return parent.window() if parent is not None else None


def ask_colour(parent: QWidget | None, colour: QColor, title: str | None = None) -> QColor:
    """The colour the person picks; an invalid colour when the window is left without one."""
    dialog = QColorDialog(colour, own_window(parent))
    dialog.setWindowTitle(_("Colour") if title is None else title)
    dialog.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog)
    fixed_dialog(dialog)
    try:
        return dialog.currentColor() if dialog.exec() == QDialog.DialogCode.Accepted.value else QColor()
    finally:
        dialog.deleteLater()


FONT_PLACE = "choose_font"


def own_font_window(font: QFont, parent: QWidget | None, title: str | None = None) -> QFontDialog:
    """The program's own font window, for the caller to run and read; it opens where it was left (D-034)."""
    dialog = QFontDialog(font, own_window(parent))
    dialog.setWindowTitle(_("Choose font") if title is None else title)
    dialog.setOption(QFontDialog.FontDialogOption.DontUseNativeDialog)
    hide_exact_fonts(dialog)  # the copies the UI scaling makes of a font are nothing to choose (D-031)
    remember_place(dialog, FONT_PLACE)
    return dialog


FILE_TYPE_CHARACTERS = 20  # the "Files of type" list asks for room for this many characters; opened, it shows all (2.0.104)


def _file_window(parent: QWidget | None, title: str, start: str, filters: str, place: str) -> QFileDialog:
    """A file window that opens where the window of this place was left (D-034)."""
    dialog = QFileDialog(own_window(parent), title, start)  # without its file types: on Windows Qt measures the list as they come
    remember_place(dialog, place)
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
    dialog.setOption(QFileDialog.Option.HideNameFilterDetails)  # "Videos", not every pattern behind it (2.0.125, the owner)
    icons = OwnFileIcons()  # folders, files and drives in the program's own icons, never the system's (D-036)
    dialog.setIconProvider(icons)
    setattr(dialog, "own_icons", icons)  # Qt does not keep the provider alive; the window does
    types = dialog.findChild(QComboBox, "fileTypeCombo")  # Qt's own name for the "Files of type" list of its file window
    if types is not None:  # it asks for room for a few words, not for its longest entry, so the window can be made narrow
        types.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        types.setMinimumContentsLength(FILE_TYPE_CHARACTERS)
    if filters:  # only now, so the list is measured by the room asked above, never by its longest entry (2.0.125)
        dialog.setNameFilter(filters)
    return dialog


def _one_chosen(dialog: QFileDialog) -> str:
    try:
        chosen = dialog.selectedFiles() if dialog.exec() == QDialog.DialogCode.Accepted.value else []
        return chosen[0] if chosen else ""
    finally:
        dialog.deleteLater()


def ask_open_file(parent: QWidget | None, title: str, start: str, filters: str, place: str) -> str:
    """One file to read; "" when the window is left without one."""
    dialog = _file_window(parent, title, start, filters, place)
    dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
    return _one_chosen(dialog)


def ask_open_files(parent: QWidget | None, title: str, start: str, filters: str, place: str) -> list[str]:
    """Several files to read; empty when the window is left without any."""
    dialog = _file_window(parent, title, start, filters, place)
    dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
    try:
        return dialog.selectedFiles() if dialog.exec() == QDialog.DialogCode.Accepted.value else []
    finally:
        dialog.deleteLater()


def _folder_window(parent: QWidget | None, title: str, start: str, place: str) -> QFileDialog:
    """A file window that shows and picks only folders."""
    dialog = _file_window(parent, title, start, "", place)
    dialog.setFileMode(QFileDialog.FileMode.Directory)
    dialog.setOption(QFileDialog.Option.ShowDirsOnly)
    return dialog


def ask_folder(parent: QWidget | None, title: str, start: str, place: str) -> str:
    """One folder; "" when the window is left without one."""
    dialog = _folder_window(parent, title, start, place)
    return _one_chosen(dialog)


def ask_folder_and_subfolders(parent: QWidget | None, title: str, start: str, subfolders: bool, place: str) -> tuple[str, bool]:
    """One folder and whether its subfolders count, asked in the same window: the tick box stands in the folder window itself,
    so the person says it where they pick the folder (D-018 item 16). "" when the window is left without a folder."""
    dialog = _folder_window(parent, title, start, place)
    box = QCheckBox(_("Include subfolders"))
    box.setChecked(subfolders)
    box.setToolTip(_("Also the videos in the folders inside the folder you pick"))
    layout = dialog.layout()
    if not isinstance(layout, QGridLayout):  # the window Qt draws (never the system's) is a grid: a change of Qt shows here at once
        raise TypeError("Qt's folder window is no longer a grid: the Include subfolders box has no place")
    layout.addWidget(box, layout.rowCount(), 0, 1, layout.columnCount())  # a row of its own under the grid
    try:
        chosen = dialog.selectedFiles() if dialog.exec() == QDialog.DialogCode.Accepted.value else []
        return (chosen[0] if chosen else ""), box.isChecked()
    finally:
        dialog.deleteLater()


def ask_save_file(parent: QWidget | None, title: str, start: str, filters: str, place: str, suffix: str = "") -> str:
    """One file to write, asking before it writes over a file that is there; "" when the window is left without one."""
    dialog = _file_window(parent, title, str(Path(start).parent) if Path(start).name else start, filters, place)
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    if Path(start).name:
        dialog.selectFile(Path(start).name)
    if suffix:
        dialog.setDefaultSuffix(suffix)
    dialog.setOption(QFileDialog.Option.DontConfirmOverwrite, False)
    return _one_chosen(dialog)


def _text_answer(dialog: QInputDialog) -> tuple[str, bool]:
    """What was typed in the window and whether OK was pressed; the window is gone afterwards."""
    try:
        accepted = dialog.exec() == QDialog.DialogCode.Accepted.value  # first the window, then what was typed in it
        return dialog.textValue(), accepted
    finally:
        dialog.deleteLater()


def ask_text(parent: QWidget | None, title: str, label: str, start: str = "") -> tuple[str, bool]:
    """One line of text, in a dialog box of a fixed size half again as wide as it needs (D-034); the second value says whether OK
    was pressed."""
    dialog = QInputDialog(own_window(parent))
    dialog.setWindowTitle(title)
    dialog.setLabelText(label)
    dialog.setTextValue(start)
    fixed_dialog(dialog, _wider(dialog))
    return _text_answer(dialog)


def ask_lines(parent: QWidget | None, title: str, label: str, place: str) -> tuple[str, bool]:
    """Several lines of text, in a window half again as wide as it needs the first time; then where it was left (D-034)."""
    dialog = QInputDialog(own_window(parent))
    dialog.setWindowTitle(title)
    dialog.setLabelText(label)
    dialog.setOption(QInputDialog.InputDialogOption.UsePlainTextEditForTextInput)
    dialog.resize(_wider(dialog))
    remember_place(dialog, place)
    return _text_answer(dialog)


class DropsDown(QComboBox):
    """A drop-down that opens under its box whenever the screen has room for it there, however near the bottom of a group the
    box itself stands; only the edge of the screen can make it open upwards instead (D-017). Then it is kept inside its window,
    as every list and menu is (the owner, 3.0.134)."""

    @override
    def showPopup(self) -> None:
        super().showPopup()
        # Qt offers no setting for where the list opens; its view's window is the popup, moved after Qt placed it
        view = self.findChild(QListView)
        popup = view.window() if view is not None else None
        if popup is None:
            return
        under = self.mapToGlobal(QPoint(0, self.height()))  # just below the box, never over its last line
        screen = self.screen().availableGeometry() if self.screen() is not None else None
        if screen is not None and under.y() + popup.height() <= screen.bottom():  # else Qt's own place, above the box, is kept
            popup.move(popup.x(), under.y())
        keep_inside(popup)  # moved after the filter of popupplace saw it show, so it is kept inside again


BOX_ICONS: dict[CMessageBox.Icon, QStyle.StandardPixmap] = {
    CMessageBox.Icon.Information: QStyle.StandardPixmap.SP_MessageBoxInformation,
    CMessageBox.Icon.Question: QStyle.StandardPixmap.SP_MessageBoxQuestion,
    CMessageBox.Icon.Warning: QStyle.StandardPixmap.SP_MessageBoxWarning,
    CMessageBox.Icon.Critical: QStyle.StandardPixmap.SP_MessageBoxCritical}


def box_icon(icon: CMessageBox.Icon) -> QIcon:
    """The program's own icon of a kind of message box, in the colours of the theme in use (D-036)."""
    which = BOX_ICONS.get(icon)
    return theme_icon(which) if which is not None else QIcon()


def use_own_message_boxes() -> None:
    """At the start, before the first box: every message box scales with the program's UI scaling and shows the program's own icons
    (APPLICATION-REQUIREMENTS 2.1, D-038)."""
    CMessageBox.setScaling(scaled_size)
    CMessageBox.setIcons(box_icon)


def _message(icon: CMessageBox.Icon, parent: QWidget | None, title: str, text: str, buttons: CMessageBox.StandardButton,
             default: CMessageBox.StandardButton) -> CMessageBox.StandardButton:
    box = CMessageBox(icon, title, text, buttons, own_window(parent))
    if default != CMessageBox.StandardButton.NoButton:
        box.setDefaultButton(default)
    fixed_dialog(box)
    try:
        box.exec()
        clicked = box.clickedButton()
        return box.standardButton(clicked) if clicked is not None else CMessageBox.StandardButton.NoButton
    finally:
        box.deleteLater()


def tell(parent: QWidget | None, title: str, text: str) -> None:
    """A message with OK: a dialog box of a fixed size, centred on the main window (D-034)."""
    _message(CMessageBox.Icon.Information, parent, title, text, CMessageBox.StandardButton.Ok, CMessageBox.StandardButton.NoButton)


def warn(parent: QWidget | None, title: str, text: str) -> None:
    """A warning with OK, as tell()."""
    _message(CMessageBox.Icon.Warning, parent, title, text, CMessageBox.StandardButton.Ok, CMessageBox.StandardButton.NoButton)


def ask_yes_no(parent: QWidget | None, title: str, text: str,
               default: CMessageBox.StandardButton = CMessageBox.StandardButton.NoButton) -> bool:
    """A question with Yes and No, as tell(); True for Yes."""
    answer = _message(CMessageBox.Icon.Question, parent, title, text, CMessageBox.StandardButton.Yes | CMessageBox.StandardButton.No,
                      default)
    return answer == CMessageBox.StandardButton.Yes


@dataclass(frozen=True)
class Choice:
    """One button of a question made by choose(): the key choose() gives back when it is clicked, its words, and the icon of its kind
    (on Linux the program's own, on Windows none, D-030)."""
    key: str
    text: str
    icon: QStyle.StandardPixmap | None = None


def choose(parent: QWidget | None, icon: QStyle.StandardPixmap | None, title: str, text: str, left: Sequence[Choice],
           right: Sequence[Choice], default: str, escape: str) -> str:
    """A question whose buttons stand where the requirements put them, which a message box of Qt cannot do: the left ones at the left
    edge, the right ones at the right edge (APPLICATION-REQUIREMENTS 5.3 rule 7, 12.1). Gives the key of the button clicked; Esc and the
    window's cross give escape. A dialog box of a fixed size, centred on the main window (D-034, D-037)."""
    return _choose(parent, icon, title, text, tuple(left), tuple(right), default, escape)


def _choose(parent: QWidget | None, icon: QStyle.StandardPixmap | None, title: str, text: str, left: tuple[Choice, ...],
            right: tuple[Choice, ...], default: str, escape: str) -> str:
    box = QDialog(own_window(parent))
    box.setWindowTitle(title)
    column = QVBoxLayout(box)
    set_scaled_margins(column, QMargins(QUESTION_EDGE, QUESTION_EDGE, QUESTION_EDGE, QUESTION_EDGE))
    set_scaled_spacing(column, QUESTION_ABOVE_BUTTONS)
    top = QHBoxLayout()
    set_scaled_spacing(top, QUESTION_BESIDE_ICON)
    if icon is not None:
        picture = QLabel()
        shown = icon

        def draw() -> None:
            size = box.style().pixelMetric(QStyle.PixelMetric.PM_MessageBoxIconSize, None, box)
            picture.setPixmap(box.style().standardIcon(shown, None, box).pixmap(size, size))

        when_scaled(picture, draw)
        top.addWidget(picture, 0, Qt.AlignmentFlag.AlignTop)
    words = QLabel(text)
    words.setTextFormat(Qt.TextFormat.PlainText)
    words.setWordWrap(True)
    set_scaled_fixed_width(words, QUESTION_TEXT_WIDTH)
    top.addWidget(words, 1)
    column.addLayout(top)
    row = QHBoxLayout()
    set_scaled_spacing(row, QUESTION_BETWEEN_BUTTONS)
    chosen = [escape]

    def add(choice: Choice) -> None:
        button = QPushButton(choice.text)
        button.setObjectName(choice.key)  # found by its key, never by its words
        button.setAutoDefault(False)
        button.setDefault(choice.key == default)
        if choice.icon is not None:
            button_icon(button, choice.icon)

        def clicked() -> None:
            chosen[0] = choice.key
            box.accept()

        button.clicked.connect(clicked)
        row.addWidget(button)

    for choice in left:
        add(choice)
    row.addStretch(1)
    for choice in right:
        add(choice)
    column.addLayout(row)
    fixed_dialog(box)
    try:
        box.exec()
        return chosen[0]
    finally:
        box.deleteLater()


def in_system_order(buttons: Sequence[tuple[QPushButton, QDialogButtonBox.ButtonRole]]) -> list[QPushButton]:
    """The buttons in the order the operating system puts them (OK, Apply, Cancel on KDE; OK, Cancel, Apply on Windows), as Qt's own
    QDialogButtonBox lays them out (APPLICATION-REQUIREMENTS 5.1.2). The box only tells the order: placed in a dialog it would make
    its first OK the default button when it shows, and Enter never presses OK in Settings (5.3 rule 5)."""
    box = QDialogButtonBox()
    stand_ins: dict[QWidget, QPushButton] = {}
    for button, role in buttons:
        stand_in = QPushButton()
        box.addButton(stand_in, role)
        stand_ins[stand_in] = button
    layout = box.layout()
    order: list[QPushButton] = []
    if layout is not None:
        for index in range(layout.count()):
            item = layout.itemAt(index)
            widget = item.widget() if item is not None else None
            if widget is not None and widget in stand_ins:
                order.append(stand_ins[widget])
    return order  # the box has no parent, so Python owns it and frees it: deleteLater as well would delete it twice
