"""Every window the program opens is its own (decision D-017): a colour, a font, a file or a folder is asked for in a window
Qt draws from the program's own palette, never in one the desktop draws in its own colours. One place decides that, so a window
added later cannot slip back to the desktop's own by accident."""
from pathlib import Path
from typing import override

from PySide6.QtCore import QPoint
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QCheckBox, QComboBox, QColorDialog, QDialog, QFileDialog, QFontDialog, QGridLayout, QInputDialog,
                               QListView, QWidget)
from chrono_thumbnails.core.language import N_, _

# --- Version ------------------------------------------------------------
__version__ = "ownwindows.py 2.0.125"

# --- Version history ----------------------------------------------------
# v2.0.125: A file window shows only the name of a file type, and can be made narrow on Windows too (the owner)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.104: A file window can be made narrower than its list of file types (the owner)
# v1.0.76: The Add Folders window asks about the subfolders itself (D-018 item 16)
# v1.0.75: Initial: the colour, font, file and folder windows of the program itself (D-017)

PICTURES = N_("Pictures (*.png *.jpg *.jpeg *.bmp *.webp);;All files (*)")
WIDER = 1.5  # a window that asks for text opens half again as wide as it needs, so a name or a web address fits (D-017)


def _wider(dialog: QDialog) -> None:
    """The window half again as wide as the width it would take by itself."""
    needed = dialog.sizeHint()
    dialog.resize(int(needed.width() * WIDER), needed.height())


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
    try:
        return dialog.currentColor() if dialog.exec() == QDialog.DialogCode.Accepted.value else QColor()
    finally:
        dialog.deleteLater()


def own_font_window(font: QFont, parent: QWidget | None, title: str | None = None) -> QFontDialog:
    """The program's own font window, for the caller to run and read."""
    dialog = QFontDialog(font, own_window(parent))
    dialog.setWindowTitle(_("Choose font") if title is None else title)
    dialog.setOption(QFontDialog.FontDialogOption.DontUseNativeDialog)
    return dialog


FILE_TYPE_CHARACTERS = 20  # the "Files of type" list asks for room for this many characters; opened, it shows all (2.0.104)


def _file_window(parent: QWidget | None, title: str, start: str, filters: str) -> QFileDialog:
    dialog = QFileDialog(own_window(parent), title, start)  # without its file types: on Windows Qt measures the list as they come
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
    dialog.setOption(QFileDialog.Option.HideNameFilterDetails)  # "Videos", not every pattern behind it (2.0.125, the owner)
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


def ask_open_file(parent: QWidget | None, title: str, start: str, filters: str) -> str:
    """One file to read; "" when the window is left without one."""
    dialog = _file_window(parent, title, start, filters)
    dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
    return _one_chosen(dialog)


def ask_open_files(parent: QWidget | None, title: str, start: str, filters: str) -> list[str]:
    """Several files to read; empty when the window is left without any."""
    dialog = _file_window(parent, title, start, filters)
    dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
    try:
        return dialog.selectedFiles() if dialog.exec() == QDialog.DialogCode.Accepted.value else []
    finally:
        dialog.deleteLater()


def ask_folder(parent: QWidget | None, title: str, start: str) -> str:
    """One folder; "" when the window is left without one."""
    dialog = _file_window(parent, title, start, "")
    dialog.setFileMode(QFileDialog.FileMode.Directory)
    dialog.setOption(QFileDialog.Option.ShowDirsOnly)
    return _one_chosen(dialog)


def ask_folder_and_subfolders(parent: QWidget | None, title: str, start: str, subfolders: bool) -> tuple[str, bool]:
    """One folder and whether its subfolders count, asked in the same window: the tick box stands in the folder window itself,
    so the person says it where they pick the folder (D-018 item 16). "" when the window is left without a folder."""
    dialog = _file_window(parent, title, start, "")
    dialog.setFileMode(QFileDialog.FileMode.Directory)
    dialog.setOption(QFileDialog.Option.ShowDirsOnly)
    box = QCheckBox(_("Include subfolders"))
    box.setChecked(subfolders)
    box.setToolTip(_("Also the videos in the folders inside the folder you pick"))
    layout = dialog.layout()
    if isinstance(layout, QGridLayout):  # the window Qt draws is a grid: the tick box gets a row of its own under it
        layout.addWidget(box, layout.rowCount(), 0, 1, layout.columnCount())
    try:
        chosen = dialog.selectedFiles() if dialog.exec() == QDialog.DialogCode.Accepted.value else []
        return (chosen[0] if chosen else ""), box.isChecked()
    finally:
        dialog.deleteLater()


def ask_save_file(parent: QWidget | None, title: str, start: str, filters: str, suffix: str = "") -> str:
    """One file to write, asking before it writes over a file that is there; "" when the window is left without one."""
    dialog = _file_window(parent, title, str(Path(start).parent) if Path(start).name else start, filters)
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    if Path(start).name:
        dialog.selectFile(Path(start).name)
    if suffix:
        dialog.setDefaultSuffix(suffix)
    dialog.setOption(QFileDialog.Option.DontConfirmOverwrite, False)
    return _one_chosen(dialog)


def ask_text(parent: QWidget | None, title: str, label: str, start: str = "") -> tuple[str, bool]:
    """One line of text, in a window half again as wide as it needs; the second value says whether OK was pressed."""
    dialog = QInputDialog(own_window(parent))
    dialog.setWindowTitle(title)
    dialog.setLabelText(label)
    dialog.setTextValue(start)
    _wider(dialog)
    try:
        accepted = dialog.exec() == QDialog.DialogCode.Accepted.value  # first the window, then what was typed in it
        return dialog.textValue(), accepted
    finally:
        dialog.deleteLater()


def ask_lines(parent: QWidget | None, title: str, label: str) -> tuple[str, bool]:
    """Several lines of text, in a window half again as wide as it needs."""
    dialog = QInputDialog(own_window(parent))
    dialog.setWindowTitle(title)
    dialog.setLabelText(label)
    dialog.setOption(QInputDialog.InputDialogOption.UsePlainTextEditForTextInput)
    _wider(dialog)
    try:
        accepted = dialog.exec() == QDialog.DialogCode.Accepted.value  # first the window, then what was typed in it
        return dialog.textValue(), accepted
    finally:
        dialog.deleteLater()


class DropsDown(QComboBox):
    """A drop-down that opens under its box whenever the screen has room for it there, however near the bottom of a window or
    of a group the box itself stands; only the edge of the screen can make it open upwards instead (D-017)."""

    @override
    def showPopup(self) -> None:
        super().showPopup()
        view = self.findChild(QListView)
        popup = view.window() if view is not None else None
        if popup is None:
            return
        under = self.mapToGlobal(QPoint(0, self.height()))  # just below the box, never over its last line
        screen = self.screen().availableGeometry() if self.screen() is not None else None
        if screen is None or under.y() + popup.height() > screen.bottom():
            return  # the screen has no room below: Qt's own place, above the box, is kept
        popup.move(popup.x(), under.y())
