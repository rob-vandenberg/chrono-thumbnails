"""Updates of Chrono Thumbnails (D-032, the application requirements, section 7). Each installed copy is updated by the installer it came from:
the Windows setup, or the Linux .deb or .rpm. A check reads GitHub's list of releases and offers the newest version above this one that
carries that installer. The download is checked against GitHub's SHA-256 fingerprint; Linux installs it through the system's own software
installer, Windows runs the setup once Chrono Thumbnails has closed. Nothing here waits for a window: the window runs these on a thread."""

import functools
import hashlib
import json
import os
import secrets
import socket
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from chrono_thumbnails.config.fields import (UPDATES_DAILY as DAILY, UPDATES_MONTHLY as MONTHLY, UPDATES_OFF as OFF,
                                             UPDATES_QUARTERLY as QUARTERLY, UPDATES_WEEKLY as WEEKLY)
from chrono_thumbnails.config.profile import config_folder
from chrono_thumbnails.engine.releases import (
    CHUNK_BYTES, RELEASES_ADDRESS, Release, ReleaseFile, UpdateFailed, download, fetch_releases, interrupter, parse_version, version_text,
)
from chrono_thumbnails.engine.tools import CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW
from chrono_thumbnails.core.programversion import program_version
from chrono_thumbnails.core.language import N_, _

# --- Version ------------------------------------------------------------
__version__ = "updates.py 3.1.148"

# --- Version history ----------------------------------------------------
# v3.1.148: The installer found by the end of its name only; the texts of the requirements, none naming the program; the Linux
#           install can be cancelled and tells a refused password (D-037)
# v3.1.147: Quarterly: every 90 days (D-037)
# v3.0.132: WINDOWS_WAITER built from the named flags of tools.py (D-034)
# v3.0.131: A path with a typographic quote reaches PowerShell whole; an update check that is Off says so itself; a skip that
#           cannot be cleared says why that is harmless (D-034)
# v2.0.122: The Windows waiter starts without a window instead of detached: detached, PowerShell never ran it, so Factory reset did not start the program again
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.120: Initial release, taken from Chrono FTP 1.0.71 (Q220, D-032), with a restart that waits at most 30 seconds


DEB: str = "deb"
RPM: str = "rpm"
WINDOWS: str = "windows"
PACKAGE_NAME: str = "chrono-thumbnails"
RPM_QUERY_SECONDS = 30  # rpm answers in a second; longer means it hangs
DBUS_REPLY_SECONDS = 60  # PackageKit may wait for the person's password before it answers
SIGNAL_BUFFER = 1000  # PackageKit signals held while the install runs
LATEST_PLAUSIBLE_TIME = 1e11  # a stored check time beyond this (the year 5138) is damage in the file
SOURCE_START_FILE: str = "chrono-thumbnails.exe" if sys.platform == "win32" else "chrono-thumbnails"  # pyproject.toml, gui-scripts
INSTALLED_PROGRAM: str = "/usr/bin/chrono-thumbnails"  # what the .deb and the .rpm install (packaging/nfpm.yaml); the new version after an update
FILE_ENDINGS: dict[str, str] = {  # how the name of the installer of each kind ends: only the end is looked at (APPLICATION-REQUIREMENTS 11.3.3)
    WINDOWS: "-x64-setup.exe",
    DEB: "-amd64.deb",
    RPM: "-x86_64.rpm",
}
STATE_FILE_NAME: str = "updates.json"  # in the settings folder: when GitHub last answered a check, and the version skipped
INTERVAL_SECONDS: dict[str, float] = {DAILY: 86_400.0, WEEKLY: 7 * 86_400.0, MONTHLY: 30 * 86_400.0, QUARTERLY: 90 * 86_400.0}
PACKAGEKIT: str = "org.freedesktop.PackageKit"
PACKAGEKIT_SUCCESS: int = 1  # PackageKit's exit code of a transaction that ended well
PACKAGEKIT_LOOK_SECONDS: float = 0.2  # how often the install looks whether the person cancelled it
PACKAGEKIT_NOT_AUTHORIZED: int = 48  # PackageKit's error code when the password question was refused (PK_ERROR_ENUM_NOT_AUTHORIZED)
PACKAGEKIT_CANCELLED: int = 3  # PackageKit's exit code of a cancelled transaction (PK_EXIT_ENUM_CANCELLED)
PACKAGEKIT_REFUSALS = ("NotAuthorized", "RefusedByPolicy")  # the D-Bus error names of a refused password question
PASSWORD_REFUSED_TEXT: str = N_("The update was not installed. Choose Install to try again.")
PACKAGEKIT_WAIT_SECONDS: float = 900.0  # no word from the system's installer for this long (its password window included): it has stalled
# Waits until the old copy's process is gone, at most 30 seconds, then starts the new one (D-032)
RESTART_WAIT_SECONDS = 30  # how long the new copy waits for the old one to end before it gives up
RESTART_WAIT_STEP = 0.2  # seconds between two looks on Linux
RESTART_WAIT: str = ('pid=$1; shift; i=0; while kill -0 "$pid" 2>/dev/null; do i=$((i+1)); '
                     f'[ "$i" -gt {round(RESTART_WAIT_SECONDS / RESTART_WAIT_STEP)} ] && exit 0; sleep {RESTART_WAIT_STEP}; done; exec "$@"')
WINDOWS_WAITER: int = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP  # the waiter outlives this program;
# never DETACHED_PROCESS: a PowerShell started without a console ends at once without running its command
NOT_INSTALLED_TEXT: str = N_("This copy was not installed from a package, so it cannot update itself. It is version {version}.")
FINGERPRINT_TEXT: str = N_("The downloaded file does not match GitHub's fingerprint, so it was not kept and nothing was installed.")
NOT_SAVED_TEXT: str = N_("The update could not be saved in {folder}: {reason}")
GONE_TEXT: str = N_("Version {version} is no longer on GitHub.")
CHANGED_TEXT: str = N_("The update has changed since it was checked, so it was not installed.")
NOT_READ_TEXT: str = N_("The update could not be read: {reason}")
NOT_THIS_COMPUTER_TEXT: str = N_("This is not an update for this computer.")
INSTALLER_FAILED_TEXT: str = N_("The system's software installer could not install the update.")
INSTALLER_SAID_TEXT: str = N_("The system's software installer could not install the update: {reason}")


class FingerprintWrong(UpdateFailed):
    """The downloaded file is not the one GitHub's fingerprint names; it was removed (APPLICATION-REQUIREMENTS 11.4 step 2.5)."""


class InstallCancelled(UpdateFailed):
    """The person cancelled the installation and the system's installer stopped it (11.4 step 3.3)."""


class PasswordRefused(UpdateFailed):
    """The person cancelled the system's question for the password: nothing was installed (11.4 step 3.6)."""


class UpdateProblem(UpdateFailed):
    """What went wrong, in the person's language and in calm words (OR-4); the window shows it as it is."""


@dataclass(frozen=True)
class UpdateState:
    checked_at: float = 0.0  # when GitHub last answered a check (seconds since 1970); 0: never
    skipped: str = ""  # the version the person chose to skip


@dataclass(frozen=True)
class UpdateCheck:
    outcome: str  # AVAILABLE, CURRENT or NOT_INSTALLED; a skipped version found by the automatic check is CURRENT
    running: str
    version: str = ""  # the newer version, when one is available
    page: str = ""  # its page on GitHub
    file_name: str = ""
    size: int = 0  # bytes


AVAILABLE: str = "available"
CURRENT: str = "current"
NOT_INSTALLED: str = "not installed"


@functools.cache
def install_kind() -> str:
    """How this copy was installed: WINDOWS, DEB or RPM; "" when it runs from the source tree or was not installed by an installer."""
    if "__compiled__" not in globals():  # Nuitka puts this name in every module it compiles: only the packaged program is updated here
        return ""
    if sys.platform == "win32":
        return WINDOWS
    if sys.platform.startswith("linux"):
        if Path(f"/var/lib/dpkg/info/{PACKAGE_NAME}.list").is_file():
            return DEB
        try:
            found = subprocess.run(["rpm", "-q", "--quiet", PACKAGE_NAME], capture_output=True, timeout=RPM_QUERY_SECONDS, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return ""
        return RPM if found.returncode == 0 else ""
    return ""


def user_agent() -> str:
    """The only thing a request to GitHub says about this computer: the program and its version (the requirements, section 7.7)."""
    return f"Chrono-Thumbnails/{program_version()}"


def _state_path() -> Path:
    return config_folder() / STATE_FILE_NAME


def read_state() -> UpdateState:
    """What is kept about updates; a missing or damaged file is no state: the next check is due and nothing is skipped (OR-4)."""
    try:
        data: object = json.loads(_state_path().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return UpdateState()
    if not isinstance(data, dict):
        return UpdateState()
    fields = cast(dict[str, object], data)
    checked, skipped = fields.get("checked_at"), fields.get("skipped")
    good_time = isinstance(checked, (int, float)) and not isinstance(checked, bool) and 0 <= checked < LATEST_PLAUSIBLE_TIME
    return UpdateState(float(checked) if good_time and isinstance(checked, (int, float)) else 0.0,
                       skipped if isinstance(skipped, str) and parse_version(skipped) is not None else "")


def _write_state(state: UpdateState) -> None:
    _write_whole(_state_path(), {"checked_at": state.checked_at, "skipped": state.skipped})


def _write_whole(path: Path, content: dict[str, object]) -> None:
    """The file written whole or not at all: beside it first, then put in its place."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        temporary.write_text(json.dumps(content), encoding="utf-8")
        os.replace(temporary, path)
    except BaseException:  # a full disk leaves no half file behind (D-034)
        temporary.unlink(missing_ok=True)
        raise


def due(choice: str, now: float, state: UpdateState) -> bool:
    """Whether the automatic check should ask GitHub now: the interval chosen has passed since GitHub last answered (or the clock was
    set back past it); never with Never."""
    if choice == OFF:
        return False
    interval = INTERVAL_SECONDS[choice]  # checked where the settings were read: another value is a fault of the program (D-034)
    return not (state.checked_at <= now < state.checked_at + interval)


def _installer(release: Release, kind: str) -> ReleaseFile | None:
    """The release's file for this computer's installer: the first whose name ends as the installer's of this kind does."""
    return next((item for item in release.files if item.name.endswith(FILE_ENDINGS[kind])), None)


def installer_version(name: str, kind: str) -> tuple[int, ...] | None:
    """The version in the name of an installer of this kind, the part before its ending after the last hyphen; None for any other
    name. Only the end of the name is looked at (APPLICATION-REQUIREMENTS 11.3.3)."""
    ending = FILE_ENDINGS[kind]
    if not name.endswith(ending):
        return None
    return parse_version(name.removesuffix(ending).rsplit("-", 1)[-1])


def newest(releases: tuple[Release, ...], kind: str, running: tuple[int, ...]) -> tuple[Release, ReleaseFile] | None:
    """The newest release above the running version that carries this computer's installer."""
    found = [(release, installer) for release in releases if release.version > running for installer in (_installer(release, kind),) if installer is not None]
    return max(found, key=lambda pair: pair[0].version) if found else None


def check(by_hand: bool, clock: Callable[[], float] = time.time, address: str = RELEASES_ADDRESS, kind: str | None = None) -> UpdateCheck:
    """Look on GitHub for a newer version with this computer's installer. By hand (Check for update) a skipped version is offered again;
    the automatic check passes over it. Raises UpdateFailed when GitHub was not reached or gave no list."""
    running_text = program_version()
    running = parse_version(running_text)
    kind = install_kind() if kind is None else kind
    if not kind or running is None:
        return UpdateCheck(NOT_INSTALLED, running_text)
    releases = fetch_releases(address, user_agent())
    state = read_state()
    try:
        _write_state(UpdateState(clock(), state.skipped))
    except OSError:
        pass  # the check itself went well; it is only asked again sooner
    found = newest(releases, kind, running)
    if found is None:
        return UpdateCheck(CURRENT, running_text)
    release, installer = found
    skipped = parse_version(state.skipped)
    if not by_hand and skipped is not None and release.version <= skipped:
        return UpdateCheck(CURRENT, running_text)
    return UpdateCheck(AVAILABLE, running_text, release.tag, release.page, installer.name, installer.size)


def skip(version: str) -> None:
    """Do not offer this version again by the automatic check; a newer one is offered."""
    _write_state(UpdateState(read_state().checked_at, version))


@dataclass(frozen=True)
class Downloaded:
    path: str  # the installer, complete and checked
    version: str
    sha256: str


def fetch(
    version: str, folder: Path, progress: Callable[[int, int], None], stopped: Callable[[], bool], opened: Callable[[Callable[[], None]], None],
    address: str = RELEASES_ADDRESS, kind: str | None = None,
) -> Downloaded:
    """Download the installer of this version for this computer into the folder and check its fingerprint; a file that does not match,
    and what a stopped or failed download saved, is removed. Downloading a skipped version forgets the skip."""
    kind = install_kind() if kind is None else kind
    numbers = parse_version(version)
    if not kind or numbers is None:
        raise UpdateProblem(_(NOT_INSTALLED_TEXT).format(version=program_version()))
    installer = _release_file(kind, numbers, address, lambda sock: opened(interrupter(sock)), stopped)
    target = folder / installer.name
    partial = folder / f"{installer.name}.{secrets.token_hex(4)}.part"  # its own: a download stopped a moment ago never touches it
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with open(partial, "wb") as sink:
            fingerprint = download(installer, sink, user_agent(), progress, stopped, opened=opened)
            sink.flush()
            os.fsync(sink.fileno())
        if fingerprint != installer.sha256:
            raise FingerprintWrong(_(FINGERPRINT_TEXT))
        os.replace(partial, target)
    except OSError as error:
        _remove(partial)
        raise UpdateProblem(_(NOT_SAVED_TEXT).format(folder=str(folder), reason=error.strerror or str(error))) from None
    except BaseException:
        _remove(partial)
        raise
    state = read_state()
    if state.skipped == version_text(numbers):
        try:
            _write_state(UpdateState(state.checked_at, ""))
        except OSError:
            pass  # this very version is installed next, and a skip only holds back versions newer than the one running (D-034)
    return Downloaded(str(target), version_text(numbers), installer.sha256)


def _remove(partial: Path) -> None:
    """What a download saved so far goes; a folder that is not there leaves nothing to remove."""
    try:
        partial.unlink(missing_ok=True)
    except OSError:
        pass


def _release_file(
    kind: str, version: tuple[int, ...], address: str, connected: Callable[[socket.socket | None], None] | None = None,
    stopped: Callable[[], bool] | None = None,
) -> ReleaseFile:
    for release in fetch_releases(address, user_agent(), connected=connected, stopped=stopped):
        installer = _installer(release, kind) if release.version == version else None
        if installer is not None:
            return installer
    raise UpdateProblem(_(GONE_TEXT).format(version=version_text(version)))


def _fingerprint(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as file:
        while piece := file.read(CHUNK_BYTES):
            hasher.update(piece)
    return hasher.hexdigest()


def unchanged(downloaded: Downloaded, kind: str | None = None) -> Path:
    """The installer, only when it is still this computer's installer and exactly the file that was checked."""
    kind = install_kind() if kind is None else kind
    path = Path(downloaded.path)
    if not kind:
        raise UpdateProblem(_(NOT_INSTALLED_TEXT).format(version=program_version()))
    if installer_version(path.name, kind) is None:
        raise UpdateProblem(_(NOT_THIS_COMPUTER_TEXT))
    try:
        matches = _fingerprint(path) == downloaded.sha256
    except OSError as error:
        raise UpdateProblem(_(NOT_READ_TEXT).format(reason=error.strerror or str(error))) from None
    if not matches:
        raise UpdateProblem(_(CHANGED_TEXT))
    return path


def install_package(downloaded: Downloaded, cancelled: Callable[[], bool] = lambda: False) -> None:
    """Linux: install the package through the system's own software installer (PackageKit), which asks for the password itself.
    Once cancelled() says so the installation is cancelled, if the installer still can: then InstallCancelled; when it has gone too
    far it goes on (APPLICATION-REQUIREMENTS 11.4 step 3). A refused password question gives PasswordRefused."""
    path = unchanged(downloaded)
    if sys.platform == "win32":
        raise UpdateProblem(_(NOT_THIS_COMPUTER_TEXT))
    _install_with_packagekit(path, cancelled)


def _install_with_packagekit(path: Path, cancelled: Callable[[], bool]) -> None:
    from jeepney import DBusAddress, HeaderFields, MatchRule, new_method_call  # noqa: PLC0415 - Linux only (Q138)
    from jeepney.bus_messages import message_bus  # noqa: PLC0415
    from jeepney.io.blocking import open_dbus_connection  # noqa: PLC0415
    from jeepney.wrappers import DBusErrorResponse, unwrap_msg  # noqa: PLC0415

    try:
        with open_dbus_connection(bus="SYSTEM") as connection:
            packagekit = DBusAddress("/org/freedesktop/PackageKit", bus_name=PACKAGEKIT, interface=PACKAGEKIT)
            transaction_path = str(unwrap_msg(connection.send_and_get_reply(new_method_call(packagekit, "CreateTransaction"), timeout=DBUS_REPLY_SECONDS))[0])
            transaction = DBusAddress(transaction_path, bus_name=PACKAGEKIT, interface=f"{PACKAGEKIT}.Transaction")
            rule = MatchRule(type="signal", interface=f"{PACKAGEKIT}.Transaction", path=transaction_path)
            unwrap_msg(connection.send_and_get_reply(message_bus.AddMatch(rule), timeout=DBUS_REPLY_SECONDS))
            with connection.filter(rule, bufsize=SIGNAL_BUFFER) as signals:
                unwrap_msg(connection.send_and_get_reply(new_method_call(transaction, "SetHints", "as", (["interactive=true"],)), timeout=DBUS_REPLY_SECONDS))
                unwrap_msg(connection.send_and_get_reply(new_method_call(transaction, "InstallFiles", "tas", (0, [str(path)])), timeout=DBUS_REPLY_SECONDS))
                details = ""
                refused = False
                cancel_asked = False
                quiet_since = time.monotonic()
                while True:
                    if cancelled() and not cancel_asked:
                        cancel_asked = True
                        try:  # the installer says no once it has gone too far: then a click on Cancel does nothing (11.4 step 3.4)
                            unwrap_msg(connection.send_and_get_reply(new_method_call(transaction, "Cancel"), timeout=DBUS_REPLY_SECONDS))
                        except DBusErrorResponse:
                            pass
                    try:
                        signal = connection.recv_until_filtered(signals, timeout=PACKAGEKIT_LOOK_SECONDS)
                    except TimeoutError:
                        if time.monotonic() - quiet_since > PACKAGEKIT_WAIT_SECONDS:
                            raise
                        continue  # nothing yet: look again whether the person cancelled
                    quiet_since = time.monotonic()
                    member = signal.header.fields.get(HeaderFields.member)
                    if member == "ErrorCode" and len(signal.body) > 1:
                        details = str(signal.body[1])
                        refused = refused or signal.body[0] == PACKAGEKIT_NOT_AUTHORIZED
                    elif member == "Finished":
                        exit_code = signal.body[0] if signal.body else None
                        if exit_code == PACKAGEKIT_SUCCESS:
                            return
                        if exit_code == PACKAGEKIT_CANCELLED:
                            raise InstallCancelled(_("The installation has been cancelled."))
                        if refused:
                            raise PasswordRefused(_(PASSWORD_REFUSED_TEXT))
                        raise UpdateProblem(_(INSTALLER_SAID_TEXT).format(reason=details) if details else _(INSTALLER_FAILED_TEXT))
    except DBusErrorResponse as error:
        if any(word in str(error.name) for word in PACKAGEKIT_REFUSALS):
            raise PasswordRefused(_(PASSWORD_REFUSED_TEXT)) from None
        raise UpdateProblem(_(INSTALLER_SAID_TEXT).format(reason=str(error.data[0]) if error.data else str(error.name))) from None
    except (OSError, TimeoutError, KeyError, ValueError) as error:
        raise UpdateProblem(_(INSTALLER_SAID_TEXT).format(reason=str(error))) from None


def start_setup(downloaded: Downloaded) -> None:
    """Windows, once Chrono Thumbnails has closed: the setup without its questions (Windows' own question for an install for all users still
    comes); it opens Chrono Thumbnails again when done."""
    path = unchanged(downloaded)
    if sys.platform == "win32":
        os.startfile(str(path), arguments="/SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS")  # noqa: S606 - the checked setup
    else:
        raise UpdateProblem(_(NOT_THIS_COMPUTER_TEXT))


POWERSHELL_QUOTES = "'\u2018\u2019\u201a\u201b"  # PowerShell ends a quoted text at the straight quote and at these four typographic ones


def powershell_quoted(part: str) -> str:
    """The text as PowerShell reads it between single quotes: every quote character it knows is doubled, so a path such as
    C:\\Users\\O’Brien stays one text (D-034)."""
    for quote in POWERSHELL_QUOTES:
        part = part.replace(quote, quote * 2)
    return "'" + part + "'"


def restart_command(kind: str | None = None) -> list[str]:
    """What starts this program again: the installed program on Linux, never sys.executable (in the packaged program Nuitka makes it
    the program folder joined with the name of the Python that built it, a file that is not there); the program file itself on
    Windows; started from the source folder, the program's own start file beside the Python of its .venv, never the interpreter
    (APPLICATION-REQUIREMENTS 11.5, D-037)."""
    found = install_kind() if kind is None else kind
    if found in (DEB, RPM):
        return [INSTALLED_PROGRAM]
    if found == WINDOWS or "__compiled__" in globals():
        return [str(Path(sys.argv[0]).resolve())]
    return [str(Path(sys.executable).parent / SOURCE_START_FILE)]


def restart(command: list[str], platform: str = sys.platform) -> None:
    """Start the program again as soon as this one has ended: a small waiter of the system's own, apart from this program, waits until
    this program's process is gone (at most 30 seconds) and then starts the command. This program ends itself at once after this
    (ui/leaving.py), so the waiter never waits long, and the new copy never finds the old one still running."""
    pid = str(os.getpid())
    if platform == "win32":
        start = f"Start-Process -FilePath {powershell_quoted(command[0])}"
        if len(command) > 1:
            start += " -ArgumentList " + ", ".join(powershell_quoted(part) for part in command[1:])
        script = f"Wait-Process -Id {pid} -Timeout {RESTART_WAIT_SECONDS} -ErrorAction SilentlyContinue; {start}"
        subprocess.Popen(  # noqa: S603, S607 - PowerShell gets this program's own number and its own path only
            ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=WINDOWS_WAITER,
        )
        return
    subprocess.Popen(  # noqa: S603 - the shell gets this program's own number and its own command only
        ["/bin/sh", "-c", RESTART_WAIT, "chrono-thumbnails-restart", pid, *command],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )
