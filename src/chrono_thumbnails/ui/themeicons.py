"""The program's own icons, drawn in the colours of the theme in use (D-036).

Qt asks the style for the icons of the file windows (Back, Forward, Up, New folder, List, Details), of the messages (information,
warning, error, question) and of a field's clear button; the file windows ask an icon provider for the icons of folders, files and
drives. On Linux those came from the desktop's icon theme and on Windows from Windows or Qt, so they differed. Here every one is
drawn from the program's own shapes, in the colours of its theme table, so they are the same on both. An icon the program has no
shape for is left out, never taken from elsewhere."""

from typing import override

from PySide6.QtCore import QByteArray, QFileInfo, QRectF, Qt
from PySide6.QtGui import QAbstractFileIconProvider, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QStyle

from chrono_thumbnails.ui.themes import Theme, theme_in_use

# --- Version ------------------------------------------------------------
__version__ = "themeicons.py 3.0.140"

# --- Version history ----------------------------------------------------
# v3.0.140: Initial: folders, files, drives, arrows, views and message icons of the program's own, in the theme's colours (D-036)

SIZES: tuple[int, ...] = (16, 20, 24, 32, 48, 64, 96)  # the sizes each icon is drawn in; Qt picks the nearest

# Each shape is drawn on 24 by 24; {line}, {folder}, {info}, {warning}, {critical} and {sign} are colours of the theme.
SHAPES: dict[str, str] = {
    "folder": '<path d="M2.5 6.5a1 1 0 0 1 1-1h5.5l2 2h9.5a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1h-17a1 1 0 0 1-1-1z" fill="{folder}"/>',
    "folder_new": '<path d="M2.5 6.5a1 1 0 0 1 1-1h5.5l2 2h9.5a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1h-17a1 1 0 0 1-1-1z" fill="{folder}"/>'
                  '<path d="M12 10.5v6M9 13.5h6" stroke="{sign}" stroke-width="1.8" stroke-linecap="round"/>',
    "file": '<path d="M6 2.5h8l4.5 4.5v14.5h-12.5z" fill="none" stroke="{line}" stroke-width="1.4" stroke-linejoin="round"/>'
            '<path d="M14 2.5v4.5h4.5" fill="none" stroke="{line}" stroke-width="1.4" stroke-linejoin="round"/>',
    "drive": '<rect x="2.5" y="7.5" width="19" height="9" rx="1.5" fill="none" stroke="{line}" stroke-width="1.4"/>'
             '<circle cx="17.5" cy="12" r="1.2" fill="{folder}"/>',
    "network": '<rect x="2.5" y="4.5" width="19" height="8" rx="1.5" fill="none" stroke="{line}" stroke-width="1.4"/>'
               '<path d="M12 12.5v5M5 19.5h14" stroke="{line}" stroke-width="1.4" stroke-linecap="round"/>'
               '<circle cx="17.5" cy="8.5" r="1.2" fill="{folder}"/>',
    "computer": '<rect x="2.5" y="3.5" width="19" height="13" rx="1.5" fill="none" stroke="{line}" stroke-width="1.4"/>'
                '<path d="M8 20.5h8M12 16.5v4" stroke="{line}" stroke-width="1.4" stroke-linecap="round"/>',
    "home": '<path d="M3 11.5 12 3.5l9 8M5.5 9.5v11h13v-11" fill="none" stroke="{line}" stroke-width="1.4" stroke-linejoin="round" '
            'stroke-linecap="round"/><rect x="10" y="14.5" width="4" height="6" fill="{folder}"/>',
    "trash": '<path d="M4 6.5h16M9.5 6.5v-2h5v2M6 6.5l1 14h10l1-14" fill="none" stroke="{line}" stroke-width="1.4" '
             'stroke-linejoin="round" stroke-linecap="round"/>',
    "up": '<path d="M12 19.5v-14M6 11.5l6-6 6 6" fill="none" stroke="{line}" stroke-width="1.8" stroke-linecap="round" '
          'stroke-linejoin="round"/>',
    "down": '<path d="M12 4.5v14M6 12.5l6 6 6-6" fill="none" stroke="{line}" stroke-width="1.8" stroke-linecap="round" '
            'stroke-linejoin="round"/>',
    "back": '<path d="M19.5 12h-14M11.5 6l-6 6 6 6" fill="none" stroke="{line}" stroke-width="1.8" stroke-linecap="round" '
            'stroke-linejoin="round"/>',
    "forward": '<path d="M4.5 12h14M12.5 6l6 6-6 6" fill="none" stroke="{line}" stroke-width="1.8" stroke-linecap="round" '
               'stroke-linejoin="round"/>',
    "list": '<path d="M8.5 6.5h12M8.5 12h12M8.5 17.5h12" stroke="{line}" stroke-width="1.6" stroke-linecap="round"/>'
            '<circle cx="4.5" cy="6.5" r="1.3" fill="{line}"/><circle cx="4.5" cy="12" r="1.3" fill="{line}"/>'
            '<circle cx="4.5" cy="17.5" r="1.3" fill="{line}"/>',
    "details": '<rect x="3.5" y="4.5" width="17" height="15" rx="1" fill="none" stroke="{line}" stroke-width="1.4"/>'
               '<path d="M3.5 9.5h17M3.5 14.5h17M10 4.5v15" stroke="{line}" stroke-width="1.4"/>',
    "reload": '<path d="M19 12a7 7 0 1 1-2.05-4.95M19 4.5v3.5h-3.5" fill="none" stroke="{line}" stroke-width="1.8" '
              'stroke-linecap="round" stroke-linejoin="round"/>',
    "clear": '<circle cx="12" cy="12" r="8" fill="{line}"/><path d="M9 9l6 6M15 9l-6 6" stroke="{base}" stroke-width="1.8" '
             'stroke-linecap="round"/>',
    "information": '<circle cx="12" cy="12" r="10" fill="{info}"/><rect x="10.8" y="10" width="2.4" height="8" rx="1.2" fill="{sign}"/>'
                   '<circle cx="12" cy="6.8" r="1.5" fill="{sign}"/>',
    "question": '<circle cx="12" cy="12" r="10" fill="{info}"/><path d="M9.2 9.2a2.9 2.9 0 1 1 4.1 2.6c-.8.4-1.3 1-1.3 1.9v.8" '
                'fill="none" stroke="{sign}" stroke-width="2.2" stroke-linecap="round"/><circle cx="12" cy="17.6" r="1.4" fill="{sign}"/>',
    "warning": '<path d="M12 2.5 22 20.5H2z" fill="{warning}" stroke="{warning}" stroke-width="1.5" stroke-linejoin="round"/>'
               '<rect x="10.8" y="8.5" width="2.4" height="6.5" rx="1.2" fill="{sign}"/><circle cx="12" cy="17.6" r="1.4" fill="{sign}"/>',
    "critical": '<circle cx="12" cy="12" r="10" fill="{critical}"/><path d="M8.5 8.5l7 7M15.5 8.5l-7 7" stroke="{sign}" '
                'stroke-width="2.4" stroke-linecap="round"/>',
}

SP = QStyle.StandardPixmap
STANDARD: dict[QStyle.StandardPixmap, str] = {
    SP.SP_DirIcon: "folder", SP.SP_DirOpenIcon: "folder", SP.SP_DirClosedIcon: "folder", SP.SP_DirLinkIcon: "folder",
    SP.SP_FileIcon: "file", SP.SP_FileLinkIcon: "file", SP.SP_DriveHDIcon: "drive", SP.SP_DriveFDIcon: "drive",
    SP.SP_DriveCDIcon: "drive", SP.SP_DriveDVDIcon: "drive", SP.SP_DriveNetIcon: "network", SP.SP_ComputerIcon: "computer",
    SP.SP_DesktopIcon: "computer", SP.SP_DirHomeIcon: "home", SP.SP_TrashIcon: "trash", SP.SP_FileDialogToParent: "up",
    SP.SP_FileDialogNewFolder: "folder_new", SP.SP_FileDialogListView: "list", SP.SP_FileDialogDetailedView: "details",
    SP.SP_FileDialogBack: "back", SP.SP_ArrowBack: "back", SP.SP_ArrowLeft: "back", SP.SP_ArrowForward: "forward",
    SP.SP_ArrowRight: "forward", SP.SP_ArrowUp: "up", SP.SP_ArrowDown: "down", SP.SP_BrowserReload: "reload",
    SP.SP_LineEditClearButton: "clear", SP.SP_MessageBoxInformation: "information", SP.SP_MessageBoxQuestion: "question",
    SP.SP_MessageBoxWarning: "warning", SP.SP_MessageBoxCritical: "critical"}

_made: dict[tuple[str, str], QIcon] = {}  # per theme and shape, drawn once


def _svg(name: str, theme: Theme) -> bytes:
    shape = SHAPES[name].format(line=theme.icon, folder=theme.icon_folder, info=theme.icon_information, warning=theme.icon_warning,
                                critical=theme.icon_critical, sign=theme.icon_on_colour, base=theme.base)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{shape}</svg>'.encode()


def named_icon(name: str) -> QIcon:
    """One of the program's own icons, in the colours of the theme in use."""
    theme = theme_in_use()
    key = (theme.name, name)
    icon = _made.get(key)
    if icon is None:
        renderer = QSvgRenderer(QByteArray(_svg(name, theme)))
        icon = QIcon()
        for size in SIZES:
            pixmap = QPixmap(size, size)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            renderer.render(painter, QRectF(0, 0, size, size))
            painter.end()
            icon.addPixmap(pixmap)
        _made[key] = icon
    return icon


def theme_icon(which: QStyle.StandardPixmap) -> QIcon:
    """The style's icon of this kind: the program's own, or none at all."""
    name = STANDARD.get(which)
    return named_icon(name) if name is not None else QIcon()


class OwnFileIcons(QAbstractFileIconProvider):
    """The icons of folders, files and drives in the file windows: the program's own, never the system's (D-036)."""

    KINDS: dict[QAbstractFileIconProvider.IconType, str] = {
        QAbstractFileIconProvider.IconType.Computer: "computer", QAbstractFileIconProvider.IconType.Desktop: "computer",
        QAbstractFileIconProvider.IconType.Trashcan: "trash", QAbstractFileIconProvider.IconType.Network: "network",
        QAbstractFileIconProvider.IconType.Drive: "drive", QAbstractFileIconProvider.IconType.Folder: "folder",
        QAbstractFileIconProvider.IconType.File: "file"}

    @override
    def icon(self, which: QAbstractFileIconProvider.IconType | QFileInfo) -> QIcon:
        if isinstance(which, QFileInfo):
            if which.isRoot():
                return named_icon("drive")
            return named_icon("folder" if which.isDir() else "file")
        return named_icon(self.KINDS.get(which, "file"))
