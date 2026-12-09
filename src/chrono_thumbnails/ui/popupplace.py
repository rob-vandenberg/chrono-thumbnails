"""Every dropdown list and every menu opens inside the window it is opened from (the owner, 3.0.134). Qt keeps them on the screen
only, so a menu opened near a window's edge stood half outside it. One filter of the whole application moves each one back inside
as it shows, so a list or menu added later is kept inside too."""
from typing import override

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt
from PySide6.QtWidgets import QApplication, QMenu, QWidget

# --- Version ------------------------------------------------------------
__version__ = "popupplace.py 3.0.134"

# --- Version history ----------------------------------------------------
# v3.0.134: Initial: dropdown lists and menus open inside their own window (the owner)


def owner_window(popup: QWidget) -> QWidget | None:
    """The window a list or menu is opened from: the window of the widget it hangs from, past any menu it opened from."""
    holder = popup.parentWidget()
    while holder is not None and holder.windowType() == Qt.WindowType.Popup:
        holder = holder.parentWidget()
    return holder.window() if holder is not None else None


def place_inside(popup: QRect, window: QRect, is_menu: bool) -> QRect:
    """Where a list or menu stands inside the window. One that sticks out on the right moves left just far enough, one that sticks
    out below moves up just far enough. A list taller than the window is made as high as the window and scrolls; a menu larger than
    the window stands at its top-left corner. (Qt may already have moved it onto the screen, so the point it was opened at is not
    known here; a menu that must open to the left of its button is opened there by its window.)"""
    place = QRect(popup)
    if is_menu and (popup.width() > window.width() or popup.height() > window.height()):
        place.moveTopLeft(window.topLeft())
        return place
    if not is_menu and popup.height() > window.height():
        place.setHeight(window.height())
    if place.right() > window.right():
        place.moveLeft(window.right() - place.width() + 1)
    if place.left() < window.left():
        place.moveLeft(window.left())
    if place.bottom() > window.bottom():
        place.moveTop(window.bottom() - place.height() + 1)
    if place.top() < window.top():
        place.moveTop(window.top())
    return place


def keep_inside(popup: QWidget) -> None:
    """Moves a list or menu that is showing inside the window it was opened from; one without such a window is left as Qt placed
    it."""
    window = owner_window(popup)
    if window is None or window is popup:
        return
    area = QRect(window.mapToGlobal(QPoint(0, 0)), window.size())  # the inside of the window, without its title bar and frame
    place = place_inside(popup.geometry(), area, isinstance(popup, QMenu))
    if place != popup.geometry():
        popup.setGeometry(place)


class _KeepsPopupsInside(QObject):
    """The filter of the whole application: every list or menu, as it shows."""

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (event.type() == QEvent.Type.Show and isinstance(watched, QWidget) and watched.isWindow()
                and watched.windowType() == Qt.WindowType.Popup):
            keep_inside(watched)
        return False


_FILTER: list[_KeepsPopupsInside] = []  # module-wide: one filter for the one application, kept alive as long as the program runs


def keep_popups_inside(application: QApplication) -> None:
    """Installs the filter once; a second call changes nothing."""
    if _FILTER:
        return
    _FILTER.append(_KeepsPopupsInside(application))
    application.installEventFilter(_FILTER[0])
