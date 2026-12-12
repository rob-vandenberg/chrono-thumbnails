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
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton, QStyle, QVBoxLayout, QWidget

from chrono_thumbnails.engine import updates
from chrono_thumbnails.engine.releases import (DownloadInterrupted, DownloadStopped, GitHubBusy, GitHubUnreachable, NotGitHubAnswer,
                                               UpdateFailed, parse_version)
from chrono_thumbnails.ui.leaving import leave
from chrono_thumbnails.ui.ownwindows import Choice, choose
from chrono_thumbnails.ui.windowplace import fixed_dialog
from chrono_thumbnails.ui.scaledsizes import add_scaled_spacing, set_scaled_fixed_width, set_scaled_margins, set_scaled_spacing
from chrono_thumbnails.core.language import N_, _
from chrono_thumbnails.core.programversion import program_version

# --- Version ------------------------------------------------------------
__version__ = "updatewindows.py 3.1.148"

# --- Version history ----------------------------------------------------
# v3.1.148: The steps of APPLICATION-REQUIREMENTS 11.4: Update downloaded, Installing update with Cancel, Update complete with
#           Restart and Later, Download stopped and Installation cancelled; no question about a run; contents 420 wide; the texts
#           of 11.7 (D-037)
# v3.0.144: Skip this update stands alone at the left of the button row, Update and Later at the right
# v3.0.141: On Linux the installed update offers Restart and Close; a later check of that version shows Restart again (Q251); 24
#           above the buttons (the application requirements, 2.5 and 7.6)
# v3.0.132: A comment says why an offer waits (D-034)
# v3.0.131: The daily fallback goes: a stored choice was checked where the settings were read (D-034)
# v3.0.130: Update available and its question are dialog boxes of a fixed size, centred on the main window (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.120: Initial release, after Chrono FTP 1.0.71's update windows, with Update, Skip this update and Later (D-032, Q228)

ABOVE_BUTTONS: int = 24  # above the row of buttons, at 100 % (the application requirements, 2.5); the other gaps stay 12
CLOSE = "close"  # the key of the one button of a confirmation (choose)
CONTENT_WIDTH: int = 420  # the contents of every dialog box of the update are this wide at 100 % (APPLICATION-REQUIREMENTS 11.4)
FIRST_CHECK_MILLISECONDS: int = 10_000  # the automatic check runs shortly after the start
OFFER_RETRY_MILLISECONDS: int = 1000  # an offer that must wait for another window asks again after this long
CHECK_EVERY_MILLISECONDS: int = 3_600_000  # and then every hour while the program runs

CHECKING_TEXT: str = N_("Looking for a newer version…")  # the texts of APPLICATION-REQUIREMENTS 11.7: none names the program (D-037)
CURRENT_TEXT: str = N_("You have the newest version, {running}.")
COULD_NOT_REACH_TEXT: str = N_("GitHub could not be reached. Is this computer connected to the internet?")
NOT_GITHUB_TEXT: str = N_("GitHub could not be reached: the answer was not GitHub's. Try again later.")
GITHUB_ERROR_TEXT: str = N_("GitHub did not answer the question (error {status}). Try again later.")
NOT_INSTALLED_TEXT: str = updates.NOT_INSTALLED_TEXT
FOUND_TEXT: str = N_("Version {version} is available. You have version {running}.")
DOWNLOADING_TEXT: str = N_("Downloading version {version}")
STOPPED_TEXT: str = N_("The download has been stopped.\nThe partially downloaded file has been removed.")
DOWNLOADED_TEXT: str = N_("Version {version} was downloaded and verified.")
INSTALLING_TEXT: str = N_("Installing version {version}.")
INSTALLED_TEXT: str = N_("Version {version} has been installed.\nRestart to use the new version.")
CANCELLED_TEXT: str = N_("The installation has been cancelled.\nThe update has not been installed.")
AVAILABLE_TITLE: str = N_("Update available")
STOPPED_TITLE: str = N_("Download stopped")
DOWNLOADED_TITLE: str = N_("Update downloaded")
INSTALLING_TITLE: str = N_("Installing update")
CANCELLED_TITLE: str = N_("Installation cancelled")
COMPLETE_TITLE: str = N_("Update complete")
WHAT_IS_NEW_TEXT: str = N_("What is new in version {version} (on GitHub)")
UPDATE_TEXT: str = N_("Update")
SKIP_TEXT: str = N_("Skip This Update")
CLOSE_TEXT: str = N_("Close")
STOP_TEXT: str = N_("Stop")
INSTALL_TEXT: str = N_("Install")
CANCEL_TEXT: str = N_("Cancel")
RESTART_TEXT: str = N_("Restart")
LATER_TEXT: str = N_("Later")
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
    if isinstance(error, NotGitHubAnswer):
        return _(NOT_GITHUB_TEXT)
    if isinstance(error, GitHubBusy):
        return _(GITHUB_ERROR_TEXT).format(status=str(error.status))
    if isinstance(error, (updates.UpdateProblem, updates.FingerprintWrong, updates.PasswordRefused)):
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
            self.answered.emit(_(NOT_INSTALLED_TEXT).format(version=found.running) if found.outcome == updates.NOT_INSTALLED
                               else _(CURRENT_TEXT).format(running=found.running))
        self._then_by_hand()

    def _already_installed(self, version: str) -> bool:
        found, installed = parse_version(version), parse_version(self.installed)
        return found is not None and installed is not None and found <= installed

    def _found_words(self, version: str) -> str:
        if self._already_installed(version):
            return _(INSTALLED_TEXT).format(version=self.installed)
        return _(FOUND_TEXT).format(version=version, running=program_version())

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
    """The update as APPLICATION-REQUIREMENTS 11.4 has it, in one dialog box that goes through its steps (D-037): Update available
    (Skip This Update at the left; Update and Close), the download (only Stop), Update downloaded (Install and Close), on Linux
    Installing update (only Cancel) and Update complete (Restart and Later). While it downloads or installs, Esc and the window's
    cross do nothing. Opened with the version already installed, it is Update complete at once (Q251)."""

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
        self.cancelling = threading.Event()  # Cancel while it installs
        self.interrupt: Callable[[], None] | None = None  # breaks off the connection of a download at once
        self.busy = False  # downloading or installing
        self.title = AVAILABLE_TITLE  # the title of the step shown, in US English
        self.downloaded: updates.Downloaded | None = None
        column = QVBoxLayout(self)
        set_scaled_margins(column, QMargins(12, 12, 12, 12))
        set_scaled_spacing(column, 12)
        self.message = QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        set_scaled_fixed_width(self.message, CONTENT_WIDTH)
        column.addWidget(self.message)
        self.notes = QLabel(f'<a href="{html.escape(found.page, quote=True)}">'
                            f"{html.escape(_(WHAT_IS_NEW_TEXT).format(version=found.version))}</a>")
        self.notes.setTextFormat(Qt.TextFormat.RichText)
        self.notes.setWordWrap(True)
        set_scaled_fixed_width(self.notes, CONTENT_WIDTH)
        self.notes.setOpenExternalLinks(found.page.startswith("https://github.com/"))  # a release page only ever on GitHub
        column.addWidget(self.notes)
        self.bar = QProgressBar()
        column.addWidget(self.bar)
        add_scaled_spacing(column, ABOVE_BUTTONS - 12)  # with the column's own 12, the 24 above the buttons
        row = QHBoxLayout()
        set_scaled_spacing(row, 6)
        self.skip_button = QPushButton(_(SKIP_TEXT))  # alone at the left edge; made first, so Tab goes in the order shown
        self.update_button = QPushButton(_(UPDATE_TEXT))
        self.install_button = QPushButton(_(INSTALL_TEXT))
        self.restart_button = QPushButton(_(RESTART_TEXT))
        self.stop_button = QPushButton(_(STOP_TEXT))
        self.cancel_button = QPushButton(_(CANCEL_TEXT))
        self.close_button = QPushButton(_(CLOSE_TEXT))
        self.later_button = QPushButton(_(LATER_TEXT))
        self.buttons = (self.skip_button, self.update_button, self.install_button, self.restart_button, self.stop_button,
                        self.cancel_button, self.close_button, self.later_button)
        for button in self.buttons:
            button.setAutoDefault(False)
            row.addWidget(button)
            if button is self.skip_button:
                row.addStretch(1)
        column.addLayout(row)
        self.update_button.clicked.connect(self.update_now)
        self.skip_button.clicked.connect(self.skip)
        self.install_button.clicked.connect(self.install)
        self.restart_button.clicked.connect(self.restart)
        self.stop_button.clicked.connect(self.stop)
        self.cancel_button.clicked.connect(self.cancelling.set)  # PackageKit says whether it still can (11.4 step 3.4)
        self.close_button.clicked.connect(self.reject)
        self.later_button.clicked.connect(self.reject)
        self._progress.connect(self._show_progress)
        self._downloaded.connect(self._on_downloaded)
        self._installed.connect(self._on_installed)
        self._failed.connect(self._on_failed)
        if installed:
            self._show_complete(installed)
        else:
            self._show(AVAILABLE_TITLE, _(FOUND_TEXT).format(version=found.version, running=found.running),
                       (self.skip_button, self.update_button, self.close_button), self.update_button, notes=bool(found.page))
        fixed_dialog(self)  # a dialog box: its size follows what it shows, never the person's hand (D-034)

    def _show(self, title: str, text: str, buttons: tuple[QPushButton, ...], default: QPushButton | None, notes: bool = False,
              bar: bool = False) -> None:
        """One step: its title, its words, only its buttons, its default button."""
        self.title = title
        self.setWindowTitle(_(title))
        self.message.setText(text)
        self.notes.setVisible(notes)
        self.bar.setVisible(bar)
        for button in self.buttons:
            button.setVisible(button in buttons)
            button.setDefault(button is default)

    def skip(self) -> None:
        try:
            updates.skip(self.found.version)
        except OSError:
            pass  # not kept: the automatic check offers it once more, which harms nothing
        self.reject()

    def update_now(self) -> None:
        """The download goes on beside a run of the main window, which goes on too (11.4, a busy program)."""
        self.busy = True
        self.stopping.clear()
        self._show(AVAILABLE_TITLE, _(DOWNLOADING_TEXT).format(version=self.found.version), (self.stop_button,), None, bar=True)
        self.bar.setRange(0, 0)
        version = self.found.version

        def work() -> None:
            try:
                downloaded = updates.fetch(version, downloads_folder(), self._progress.emit, self.stopping.is_set, self._opened)
            except Exception as error:  # noqa: BLE001 - whatever it is, the window says so (OR-4); a stop is a DownloadStopped
                self._failed.emit(error)
                return
            self._downloaded.emit(downloaded)

        threading.Thread(target=work, name="update-download", daemon=True).start()

    def _opened(self, interrupt: Callable[[], None]) -> None:
        self.interrupt = interrupt
        if self.stopping.is_set():
            interrupt()

    def stop(self) -> None:
        """The download stops at once and the engine removes what it saved."""
        self.stopping.set()
        if self.interrupt is not None:
            self.interrupt()

    def _show_progress(self, done: int, total: int) -> None:
        if total > 0:
            self.bar.setRange(0, total)
            self.bar.setValue(done)

    def _on_downloaded(self, downloaded: object) -> None:
        self.busy = False
        if not isinstance(downloaded, updates.Downloaded):
            return
        self.downloaded = downloaded
        self._show_downloaded(_(DOWNLOADED_TEXT).format(version=downloaded.version))

    def _show_downloaded(self, text: str) -> None:
        self._show(DOWNLOADED_TITLE, text, (self.install_button, self.close_button), self.install_button)

    def install(self) -> None:
        downloaded = self.downloaded
        if downloaded is None:
            return
        if sys.platform == "win32":  # the program closes; the setup runs and starts the new version (11.4 step 3, Windows)
            leave(self.main_window, setup=downloaded)
            return
        self.busy = True
        self.cancelling.clear()
        self._show(INSTALLING_TITLE, _(INSTALLING_TEXT).format(version=downloaded.version), (self.cancel_button,), None)

        def work() -> None:
            try:
                updates.install_package(downloaded, self.cancelling.is_set)
            except Exception as error:  # noqa: BLE001 - whatever it is, the window says so (OR-4)
                self._failed.emit(error)
                return
            self._installed.emit(downloaded)

        threading.Thread(target=work, name="update-install", daemon=True).start()

    def _on_installed(self, downloaded: object) -> None:
        self.busy = False
        if not isinstance(downloaded, updates.Downloaded):
            return
        self.installed.emit(downloaded.version)
        self._show_complete(downloaded.version)

    def _show_complete(self, version: str) -> None:
        """Installed; this copy keeps running the old version until it starts again (11.4 step 4)."""
        self._show(COMPLETE_TITLE, _(INSTALLED_TEXT).format(version=version), (self.restart_button, self.later_button), self.restart_button)

    def restart(self) -> None:
        """The program ends at once, a run with it, and the new version starts (11.4, a busy program; 11.5)."""
        leave(self.main_window)

    def _on_failed(self, error: object) -> None:
        self.busy = False
        if isinstance(error, DownloadStopped):
            self._after_closing(STOPPED_TITLE, STOPPED_TEXT)
        elif isinstance(error, updates.InstallCancelled):
            self._after_closing(CANCELLED_TITLE, CANCELLED_TEXT)
        elif isinstance(error, updates.PasswordRefused) and self.downloaded is not None:
            self._show_downloaded(str(error))  # nothing installed: the installation is offered again (11.4 step 3.6)
        else:
            self._show(self.title, answer_of(error) if isinstance(error, Exception) else _(NOT_DOWNLOADED_TEXT),
                       (self.close_button,), self.close_button)

    def _after_closing(self, title: str, text: str) -> None:
        """This dialog box closes; a confirmation with only Close says what happened (11.4 steps 2.3 and 3.3)."""
        self.reject()
        owner = self.main_window if isinstance(self.main_window, QWidget) else None
        choose(owner, QStyle.StandardPixmap.SP_MessageBoxInformation, _(title), _(text), (),
               (Choice(CLOSE, _(CLOSE_TEXT), QStyle.StandardPixmap.SP_DialogCloseButton),), CLOSE, CLOSE)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        if self.busy:  # the cross does nothing while it downloads or installs (11.4 steps 2.4 and 3.5)
            event.ignore()
            return
        super().closeEvent(event)

    @override
    def reject(self) -> None:
        if self.busy:  # Esc does nothing while it downloads or installs
            return
        super().reject()
