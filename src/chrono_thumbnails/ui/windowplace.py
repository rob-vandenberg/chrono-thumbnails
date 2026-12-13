"""Where a window opens (decision D-034, APPLICATION-REQUIREMENTS 2.2 and 2.4). A window, one where the person works, keeps its
size and place in settings.json under a fixed key of its own and opens there again; the first time, or when that place is on no
screen any more, it opens centred on the main window. A dialog box, one that tells or asks one thing, has a fixed size, no maximize
or minimize button, and opens centred on the main window."""
from typing import override

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QApplication, QDialog, QLayout, QMainWindow, QWidget

from chrono_thumbnails.config.settings import Settings, load_settings, save_settings
from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.ui.programscale import program_scale

# --- Version ------------------------------------------------------------
__version__ = "windowplace.py 3.1.154"

# --- Version history ----------------------------------------------------
# v3.1.154: A CMessageBox sets its own fixed size from its text and the UI scaling (D-038)
# v3.0.131: The filters are held while their window lives, so Qt never calls one whose fields are gone (D-034)
# v3.0.130: Initial: every window remembers its size and place under a fixed key, every dialog box is fixed (D-034)

MAXIMIZED = "maximized"


def main_window() -> QMainWindow | None:
    """The program's main window, when it stands on the screen."""
    application = QApplication.instance()
    if not isinstance(application, QApplication):
        return None
    for widget in application.topLevelWidgets():
        if isinstance(widget, QMainWindow) and widget.isVisible():
            return widget
    return None


def centre_on_main_window(window: QWidget) -> None:
    """Centred on the main window, or on the screen when the main window is not visible (2.2 item 4, 2.4 item 3); never past the
    edge of that screen, as a main window near the edge would otherwise push it partly off."""
    main = main_window()
    screen = main.screen() if main is not None and main is not window else window.screen() or QApplication.primaryScreen()
    if screen is None:
        return
    room = screen.availableGeometry()
    centre = main.frameGeometry().center() if main is not None and main is not window else room.center()
    size = window.size()
    window.move(inside(centre - QPoint(size.width() // 2, size.height() // 2), size, room))


def inside(corner: QPoint, size: QSize, room: QRect) -> QPoint:
    """The corner moved just far enough that a window of this size stands wholly in the room, as far as it fits."""
    return QPoint(max(room.left(), min(corner.x(), room.right() + 1 - size.width())),
                  max(room.top(), min(corner.y(), room.bottom() + 1 - size.height())))


def _owner_settings(window: QWidget) -> Settings | None:
    """The settings the program holds while it runs: those of the window this one hangs from, or of the main window. The same
    object the main window writes when it closes, so a place kept here is never written over with an older one."""
    widget: QWidget | None = window.parentWidget()
    while widget is not None:
        held = getattr(widget, "settings", None)
        if isinstance(held, Settings):
            return held
        widget = widget.parentWidget()
    main = main_window()
    held = getattr(main, "settings", None) if main is not None else None
    return held if isinstance(held, Settings) else None


def _stored(window: QWidget, key: str) -> str:
    settings = _owner_settings(window)
    return (settings if settings is not None else load_settings()).window_places.get(key, "")


def _store(window: QWidget, key: str, value: str) -> None:
    """The place goes into the settings the program holds, and into the file on its own: the held settings may carry values the
    Settings window shows but that were not applied yet, which must never reach the file by way of a window's place (a reviewer of
    3.0.130)."""
    held = _owner_settings(window)
    if held is not None:
        held.window_places[key] = value
    on_disk = load_settings()
    if on_disk.problems:  # a settings file with values this program could not use is never written over for a place alone
        return
    on_disk.window_places[key] = value
    try:
        save_settings(on_disk)
    except OSError:
        pass  # the place stays in the settings the program holds; it is written with them when the main window closes


def place_text(window: QWidget) -> str:
    """The place as it is kept: x and y of the window's frame, as move() takes them, and the width and height inside the frame as at a
    UI scaling of 100 %, so the window keeps its size in a later scale (D-031); and "maximized" when it was."""
    maximized = window.isMaximized()
    frame = window.geometry().topLeft() - window.pos()  # the title bar and the border the system puts around it
    rect = window.normalGeometry() if maximized else window.geometry()
    corner = rect.topLeft() - frame
    factor = program_scale() / 100.0
    parts = [str(corner.x()), str(corner.y()), str(round(rect.width() / factor)), str(round(rect.height() / factor))]
    return ",".join([*parts, MAXIMIZED] if maximized else parts)


def stored_place(text: str) -> tuple[QRect, bool] | None:
    """The place as kept by place_text, at the UI scaling in use; None for a text that is no place (OR-4)."""
    parts = text.split(",")
    maximized = len(parts) == 5 and parts[4] == MAXIMIZED
    if len(parts) != 4 and not maximized:
        return None
    try:
        x, y, width, height = (int(part) for part in parts[:4])
    except ValueError:
        return None
    if width <= 0 or height <= 0:
        return None
    factor = program_scale() / 100.0
    return QRect(x, y, round(width * factor), round(height * factor)), maximized


TITLE_BAR_DEPTH = 10  # pixels below the frame's top edge: a point there lies in the title bar, by which a window is dragged


def screen_of(rect: QRect) -> QRect | None:
    """The room of the screen that holds the middle of this place's title bar, so the window can be dragged; None when no screen
    there now does, as after a monitor was unplugged (2.2 item 4)."""
    handle = QPoint(rect.center().x(), rect.top() + TITLE_BAR_DEPTH)
    for screen in QApplication.screens():
        if screen.availableGeometry().contains(handle):
            return screen.availableGeometry()
    return None


_WATCHING: set[QObject] = set()  # the filters below, held here as long as their window lives: Qt keeps only the C++ side, and a
# filter whose Python side was collected would be called without its own fields


def _held_while_alive(watcher: QObject) -> None:
    _WATCHING.add(watcher)
    watcher.destroyed.connect(lambda: _WATCHING.discard(watcher))


class _KeepsPlace(QObject):
    """Restores the window's place when it shows, and keeps it when it hides: OK, Cancel, Esc and the close button all hide it."""

    def __init__(self, window: QWidget, key: str) -> None:
        super().__init__(window)
        self.window = window
        self.key = key
        self.shown = False
        self.centring = False
        window.installEventFilter(self)
        _held_while_alive(self)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.window:
            if event.type() == QEvent.Type.Show and not self.shown:
                self.shown = True
                self.restore()
            elif event.type() == QEvent.Type.Resize and self.centring:
                centre_on_main_window(self.window)
            elif event.type() == QEvent.Type.ShowToParent:
                self.centring = False
            elif event.type() == QEvent.Type.Hide and self.shown and not event.spontaneous():
                _store(self.window, self.key, place_text(self.window))
        return super().eventFilter(watched, event)

    def restore(self) -> None:
        found = stored_place(_stored(self.window, self.key))
        room = screen_of(found[0]) if found is not None else None
        if found is None or room is None:
            # the first time, or its place is on no screen any more (2.2 item 4); centred again while it still sizes itself as it shows
            self.centring = True
            centre_on_main_window(self.window)
            return
        rect, maximized = found
        size = rect.size().boundedTo(room.size())  # never larger than the screen it stands on now
        self.window.resize(size)
        self.window.move(inside(rect.topLeft(), size, room))  # the frame's corner, never past the edge of that screen
        if maximized:
            self.window.setWindowState(self.window.windowState() | Qt.WindowState.WindowMaximized)


def remember_place(window: QWidget, key: str) -> None:
    """The window keeps its size and place under this key, never its title, which changes with the language (2.2). Its size as it
    stands now is the size it opens at the first time, centred on the main window."""
    _KeepsPlace(window, key)


class _Centres(QObject):
    """Centres the window every time it shows; again at every size it takes while it shows, as a message box measures its text in
    its own showEvent, after this filter saw the Show (ShowToParent comes when the showing is over)."""

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self.window = window
        self.showing = False
        window.installEventFilter(self)
        _held_while_alive(self)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.window:
            if event.type() == QEvent.Type.Show:
                self.showing = True
                centre_on_main_window(self.window)
            elif event.type() == QEvent.Type.Resize and self.showing:
                centre_on_main_window(self.window)
            elif event.type() == QEvent.Type.ShowToParent:
                self.showing = False
        return super().eventFilter(watched, event)


def fixed_dialog(dialog: QDialog, size: QSize | None = None) -> None:
    """A dialog box: a fixed size (its layout's own, or the size given), no maximize or minimize button, centred on the main window
    (2.4). A message box sets its own fixed size from its text."""
    dialog.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, False)
    dialog.setWindowFlag(Qt.WindowType.WindowMinimizeButtonHint, False)
    dialog.setWindowFlag(Qt.WindowType.MSWindowsFixedSizeDialogHint, True)
    if size is not None:
        layout = dialog.layout()
        if layout is not None:  # a layout that keeps its own least and largest size would undo the size given when it shows
            layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        dialog.setFixedSize(size)
    elif not isinstance(dialog, CMessageBox):
        layout = dialog.layout()
        if layout is not None:
            layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
    _Centres(dialog)
