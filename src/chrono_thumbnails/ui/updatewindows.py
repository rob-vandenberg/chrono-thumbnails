"""Updates of Chrono Thumbnails in the window (D-032, the application requirements, section 7): the automatic check, Check now on
Settings > General, and the window that offers a newer version. [Update] downloads it and installs it; on Windows the setup starts the
new version, on Linux the window then offers [Restart] and [Close] (the application requirements, 7.6); [Skip this update] is not
offered again by the automatic check; [Later] closes the window (Q228). After [Close] a check that finds the version already installed
shows [Restart] again instead of downloading it once more (the owner, Q251).
The work itself is the engine's (engine/updates.py), done on a thread of its own so the window never stalls."""
import html
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Protocol, override

from PySide6.QtCore import QMargins, QObject, QStandardPaths, Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QVBoxLayout, QWidget

from chrono_thumbnails.engine import updates
from chrono_thumbnails.engine.releases import DownloadInterrupted, DownloadStopped, GitHubBusy, GitHubUnreachable, UpdateFailed, parse_version
from chrono_thumbnails.ui.leaving import leave
from chrono_thumbnails.ui.ownwindows import ask_yes_no
from chrono_thumbnails.ui.windowplace import fixed_dialog
from chrono_thumbnails.ui.scaledsizes import add_scaled_spacing, set_scaled_margins, set_scaled_minimum_width, set_scaled_spacing
from chrono_thumbnails.core.language import N_, _

# --- Version ------------------------------------------------------------
__version__ = "updatewindows.py 3.0.144"

# --- Version history ----------------------------------------------------
# v3.0.144: Skip this update stands alone at the left of the button row, Update and Later at the right
# v3.0.141: On Linux the installed update offers Restart and Close; a later check of that version shows Restart again (Q251); 24
#           above the buttons (the application requirements, 2.5 and 7.6)
# v3.0.132: A comment says why an offer waits (D-034)
# v3.0.131: The daily fallback goes: a stored choice was checked where the settings were read (D-034)
# v3.0.130: Update available and its question are dialog boxes of a fixed size, centred on the main window (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.120: Initial release, after Chrono FTP 1.0.71's update windows, with Update, Skip this update and Later (D-032, Q228)

ABOVE_BUTTONS: int = 24  # above the row of buttons, at 100 % (the application requirements, 2.5); the other gaps stay 12
WINDOW_WIDTH: int = 460  # the text of the window wraps at this width, at 100 %
FIRST_CHECK_MILLISECONDS: int = 10_000  # the automatic check runs shortly after the start
OFFER_RETRY_MILLISECONDS: int = 1000  # an offer that must wait for another window asks again after this long
CHECK_EVERY_MILLISECONDS: int = 3_600_000  # and then every hour while the program runs
MEGABYTE: int = 1024 * 1024

CHECKING_TEXT: str = N_("Checking…")
CURRENT_TEXT: str = N_("You have the newest version, {running}.")
FOUND_TEXT: str = N_("Chrono Thumbnails {version} is available.")
NOT_INSTALLED_TEXT: str = N_("This copy was not installed with an installer, so it can't be updated here.")
COULD_NOT_REACH_TEXT: str = N_("GitHub could not be reached. Try again later.")
GITHUB_BUSY_TEXT: str = N_("GitHub did not answer the question. Try again later.")
AVAILABLE_TITLE: str = N_("Update available")
AVAILABLE_TEXT: str = N_("Chrono Thumbnails {version} is available. You have {running}.")
WHAT_IS_NEW_TEXT: str = N_("What is new in Chrono Thumbnails {version} (on GitHub)")
UPDATE_TEXT: str = N_("Update")
SKIP_TEXT: str = N_("Skip this update")
LATER_TEXT: str = N_("Later")
STOP_TEXT: str = N_("Stop")
CLOSE_TEXT: str = N_("Close")
RESTART_TEXT: str = N_("Restart")
INSTALLED_TEXT: str = N_("Chrono Thumbnails {version} is installed. Restart the program to use it.")
BUSY_TEXT: str = N_("Thumbnails are being made. The update stops this run and starts Chrono Thumbnails again. Go on?")
DOWNLOADING_TEXT: str = N_("Downloading the update…")
DOWNLOADING_SIZE_TEXT: str = N_("Downloading the update… {done:,} of {total:,} MB")
INSTALLING_TEXT: str = N_("Installing the update… your system may ask for its password.")
INTERRUPTED_TEXT: str = N_("The download was interrupted. Try again later.")
NOT_DOWNLOADED_TEXT: str = N_("The update could not be downloaded. Try again later.")


class MainWindowPart(Protocol):
    """The part of the main window the updates need."""

    def isVisible(self) -> bool: ...  # noqa: N802 - Qt's name

    def running(self) -> bool: ...

    def stop_for_leaving(self) -> None: ...


def downloads_folder() -> Path:
    found = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    return Path(found) if found else Path.home() / "Downloads"


def answer_of(error: Exception) -> str:
    """The calm words for a check or a download that failed (OR-4)."""
    if isinstance(error, DownloadInterrupted):
        return _(INTERRUPTED_TEXT)
    if isinstance(error, GitHubUnreachable):
        return _(COULD_NOT_REACH_TEXT)
    if isinstance(error, GitHubBusy):
        return _(GITHUB_BUSY_TEXT)
    if isinstance(error, updates.UpdateProblem):
        return str(error)
    return _(NOT_DOWNLOADED_TEXT)


class Updates(QObject):
    """The checks of the whole program: the automatic one, shortly after the start and then every hour when the interval chosen has
    passed since GitHub last answered, and Check now, which always checks. A failed automatic check stays silent."""

    answered = Signal(str)  # the words beside Check now
    _checked = Signal(object, bool)  # from the thread: what the check found, and whether it was asked for by hand
    _failed = Signal(object, bool)

    def __init__(self, main_window: MainWindowPart | None, choice: Callable[[], str], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.main_window = main_window
        self.choice = choice  # the setting Check for updates as it stands
        self.checking = False
        self.asked_by_hand = False  # Check now while the automatic check was still going: it checks once that one is done
        self.window: UpdateWindow | None = None
        self.installed = ""  # the version installed while this copy runs (Linux), until it starts again (Q251)
        self._checked.connect(self._on_checked)
        self._failed.connect(self._on_failed)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.automatic)

    def start(self) -> None:
        QTimer.singleShot(FIRST_CHECK_MILLISECONDS, self, self.automatic)
        self.timer.start(CHECK_EVERY_MILLISECONDS)

    def automatic(self) -> None:
        if self.checking or self.window is not None or not updates.due(self.choice(), time.time(), updates.read_state()):
            return
        self._check(by_hand=False)

    def check_now(self) -> None:
        self.answered.emit(_(CHECKING_TEXT))
        if self.checking:
            self.asked_by_hand = True  # never a click that says nothing (a reviewer of 2.0.120)
            return
        self._check(by_hand=True)

    def _then_by_hand(self) -> None:
        if not self.asked_by_hand:
            return
        self.asked_by_hand = False
        if self.window is not None:
            self.answered.emit(self._found_words(self.window.found.version))
        else:
            self._check(by_hand=True)

    def _check(self, by_hand: bool) -> None:
        self.checking = True

        def work() -> None:
            try:
                found = updates.check(by_hand)
            except Exception as error:  # noqa: BLE001 - whatever it is, the check ends and says so when asked by hand (OR-4)
                self._failed.emit(error, by_hand)
                return
            self._checked.emit(found, by_hand)

        threading.Thread(target=work, name="update-check", daemon=True).start()

    def _on_checked(self, found: object, by_hand: bool) -> None:
        self.checking = False
        if not isinstance(found, updates.UpdateCheck):
            return
        if found.outcome == updates.AVAILABLE:
            if by_hand:
                self.answered.emit(self._found_words(found.version))
            self._offer(found, by_hand)
        elif by_hand:
            self.answered.emit(_(NOT_INSTALLED_TEXT) if found.outcome == updates.NOT_INSTALLED else _(CURRENT_TEXT).format(running=found.running))
        self._then_by_hand()

    def _already_installed(self, version: str) -> bool:
        found, installed = parse_version(version), parse_version(self.installed)
        return found is not None and installed is not None and found <= installed

    def _found_words(self, version: str) -> str:
        if self._already_installed(version):
            return _(INSTALLED_TEXT).format(version=self.installed)
        return _(FOUND_TEXT).format(version=version)

    def _now_installed(self, version: str) -> None:
        self.installed = version

    def _on_failed(self, error: object, by_hand: bool) -> None:
        self.checking = False
        if by_hand and isinstance(error, Exception):
            self.answered.emit(answer_of(error))
        self._then_by_hand()

    def _offer(self, found: updates.UpdateCheck, by_hand: bool) -> None:
        """The window waits until the main window is on the screen; offered by the automatic check, it never takes the keyboard."""
        if self.window is not None:
            self.window.raise_()
            return
        if self.main_window is not None and not self.main_window.isVisible():
            # the main window is not shown yet or is closing: the offer waits and asks again
            QTimer.singleShot(OFFER_RETRY_MILLISECONDS, self, lambda: self._offer(found, by_hand))
            return
        # a child of an open Settings window, so it can be used while Settings is open (a reviewer of 2.0.120)
        modal = QApplication.activeModalWidget()
        installed = self.installed if self._already_installed(found.version) else ""
        self.window = UpdateWindow(found, self.main_window, modal if modal is not None else None, installed=installed)
        self.window.installed.connect(self._now_installed)
        self.window.finished.connect(self._window_closed)
        self.window.destroyed.connect(self._window_gone)
        if not by_hand:
            self.window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.window.show()

    def _window_closed(self) -> None:
        if self.window is not None:
            self.window.deleteLater()
        self.window = None

    def _window_gone(self) -> None:
        self.window = None  # it went with the Settings window it stood on


class UpdateWindow(QDialog):
    """Update available: the version, the link to what is new, and [Update], [Skip this update] and [Later]. After [Update] it shows
    the download with [Stop], then the install; on Linux it then says the update is installed, with [Restart] and [Close]. Opened with
    the version already installed, it shows that at once (Q251)."""

    installed = Signal(str)  # the version the system's installer has just installed (Linux)

    _progress = Signal(int, int)
    _downloaded = Signal(object)
    _installed = Signal(object)
    _failed = Signal(object)

    def __init__(self, found: updates.UpdateCheck, main_window: MainWindowPart | None, parent: QWidget | None = None,
                 installed: str = "") -> None:
        super().__init__(parent)
        self.found = found
        self.main_window = main_window
        self.stopping = threading.Event()
        self.interrupt: Callable[[], None] | None = None  # breaks off the connection of a download at once
        self.installing = False
        self.working = False
        self.run_may_stop = False  # the person said yes to stopping the run that is going, at [Update]
        self.setWindowTitle(_(AVAILABLE_TITLE))
        column = QVBoxLayout(self)
        set_scaled_margins(column, QMargins(12, 12, 12, 12))
        set_scaled_spacing(column, 12)
        self.message = QLabel(_(AVAILABLE_TEXT).format(version=found.version, running=found.running))
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        set_scaled_minimum_width(self.message, WINDOW_WIDTH)
        column.addWidget(self.message)
        self.notes = QLabel(f'<a href="{html.escape(found.page, quote=True)}">'
                            f"{html.escape(_(WHAT_IS_NEW_TEXT).format(version=found.version))}</a>")
        self.notes.setTextFormat(Qt.TextFormat.RichText)
        self.notes.setOpenExternalLinks(found.page.startswith("https://github.com/"))  # a release page only ever on GitHub
        self.notes.setVisible(bool(found.page))
        column.addWidget(self.notes)
        self.bar = QProgressBar()
        self.bar.setVisible(False)
        column.addWidget(self.bar)
        add_scaled_spacing(column, ABOVE_BUTTONS - 12)  # with the column's own 12, the 24 above the buttons
        row = QHBoxLayout()
        set_scaled_spacing(row, 6)
        self.skip_button = QPushButton(_(SKIP_TEXT))  # alone at the left edge; made first, so Tab goes in the order shown
        self.update_button = QPushButton(_(UPDATE_TEXT))
        self.later_button = QPushButton(_(LATER_TEXT))
        self.stop_button = QPushButton(_(STOP_TEXT))
        self.restart_button = QPushButton(_(RESTART_TEXT))
        self.close_button = QPushButton(_(CLOSE_TEXT))
        for button in (self.skip_button, self.update_button, self.later_button, self.stop_button, self.restart_button, self.close_button):
            button.setAutoDefault(False)
            row.addWidget(button)
            if button is self.skip_button:
                row.addStretch(1)
        self.update_button.setDefault(True)
        self.stop_button.setVisible(False)
        self.restart_button.setVisible(False)
        self.close_button.setVisible(False)
        column.addLayout(row)
        self.update_button.clicked.connect(self.update_now)
        self.skip_button.clicked.connect(self.skip)
        self.later_button.clicked.connect(self.reject)
        self.stop_button.clicked.connect(self.stop)
        self.restart_button.clicked.connect(self.restart)
        self.close_button.clicked.connect(self.reject)
        self._progress.connect(self._show_progress)
        self._downloaded.connect(self._install)
        self._installed.connect(self._show_installed)
        self._failed.connect(self._show_failure)
        if installed:
            self._offer_restart(installed)
        fixed_dialog(self)  # a dialog box: its size follows what it shows, never the person's hand (D-034)

    def skip(self) -> None:
        try:
            updates.skip(self.found.version)
        except OSError:
            pass  # not kept: the automatic check offers it once more, which harms nothing
        self.reject()

    def update_now(self) -> None:
        if self.main_window is not None and self.main_window.running():
            if not ask_yes_no(self, _(AVAILABLE_TITLE), _(BUSY_TEXT), QMessageBox.StandardButton.No):
                return
            self.run_may_stop = True
        self.working = True
        for button in (self.update_button, self.skip_button, self.later_button):
            button.setVisible(False)
        self.stop_button.setVisible(True)
        self.message.setText(_(DOWNLOADING_TEXT))
        self.bar.setRange(0, 0)
        self.bar.setVisible(True)
        version = self.found.version

        def work() -> None:
            try:
                downloaded = updates.fetch(version, downloads_folder(), self._progress.emit, self.stopping.is_set, self._opened)
            except DownloadStopped:
                self._failed.emit(None)
                return
            except Exception as error:  # noqa: BLE001 - whatever it is, the window says so and offers Close (OR-4)
                self._failed.emit(error)
                return
            self._downloaded.emit(downloaded)

        threading.Thread(target=work, name="update-download", daemon=True).start()

    def _opened(self, interrupt: Callable[[], None]) -> None:
        self.interrupt = interrupt
        if self.stopping.is_set():
            interrupt()

    def stop(self) -> None:
        """The download stops at once and removes what it saved (the engine does)."""
        self.stopping.set()
        if self.interrupt is not None:
            self.interrupt()

    def _show_progress(self, done: int, total: int) -> None:
        if total > 0:
            self.bar.setRange(0, total)
            self.bar.setValue(done)
            self.message.setText(_(DOWNLOADING_SIZE_TEXT).format(done=done // MEGABYTE, total=max(1, total // MEGABYTE)))

    def _install(self, downloaded: object) -> None:
        if not isinstance(downloaded, updates.Downloaded):
            return
        self.stop_button.setVisible(False)
        if sys.platform == "win32":  # the setup runs once this program has ended, and opens it again
            self.working = False
            leave(self.main_window, setup=downloaded)
            return
        self.message.setText(_(INSTALLING_TEXT))
        self.bar.setRange(0, 0)
        self.installing = True  # the window stays until the system's installer is done, so the restart is never lost

        def work() -> None:
            try:
                updates.install_package(downloaded)
            except Exception as error:  # noqa: BLE001 - whatever it is, the window says so and offers Close (OR-4)
                self._failed.emit(error)
                return
            self._installed.emit(downloaded)

        threading.Thread(target=work, name="update-install", daemon=True).start()

    def _show_installed(self, downloaded: object) -> None:
        self.working = False
        self.installing = False
        if not isinstance(downloaded, updates.Downloaded):
            return
        self.installed.emit(downloaded.version)
        self._offer_restart(downloaded.version)

    def _offer_restart(self, version: str) -> None:
        """The update is installed; this copy keeps running the old version until it starts again (7.6)."""
        for button in (self.update_button, self.skip_button, self.later_button, self.stop_button):
            button.setVisible(False)
        self.bar.setVisible(False)
        self.notes.setVisible(False)
        self.message.setText(_(INSTALLED_TEXT).format(version=version))
        self.restart_button.setVisible(True)
        self.close_button.setVisible(True)
        self.close_button.setDefault(False)
        self.restart_button.setDefault(True)

    def restart(self) -> None:
        """The program ends and the new version starts; a run started since [Update] is asked about first, as [Update] asks."""
        if self.main_window is not None and self.main_window.running() and not self.run_may_stop:
            if not ask_yes_no(self, _(AVAILABLE_TITLE), _(BUSY_TEXT), QMessageBox.StandardButton.No):
                return
        leave(self.main_window)

    def _show_failure(self, error: object) -> None:
        self.working = False
        self.installing = False
        self.bar.setVisible(False)
        self.stop_button.setVisible(False)
        self.close_button.setVisible(True)
        self.close_button.setDefault(True)
        if error is None:  # stopped by the person: nothing to say, the window closes
            self.reject()
            return
        self.message.setText(answer_of(error) if isinstance(error, Exception) else _(NOT_DOWNLOADED_TEXT))

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        if self.installing:
            event.ignore()
            return
        self.stop()  # a download still going stops and removes what it saved
        super().closeEvent(event)

    @override
    def reject(self) -> None:
        if self.installing:
            return
        self.stop()
        super().reject()

