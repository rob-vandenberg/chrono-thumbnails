"""Settings > General, step 3 (D-032): Check for updates with Check now, the window that offers an update with Update, Skip this update
and Later, Factory reset, and the end of the program for an update or a factory reset."""
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import QApplication, QComboBox, QPushButton, QSlider
from pytestqt.qtbot import QtBot

from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.config.fields import GENERAL, UPDATES_DAILY, UPDATES_QUARTERLY
from chrono_thumbnails.core import language
from chrono_thumbnails.config.profile import Profile, config_folder, save_profile
from chrono_thumbnails.config.settings import load_settings
from chrono_thumbnails.engine import updates
from chrono_thumbnails.engine.factoryreset import FactoryResetFailed, delete_all_settings
from chrono_thumbnails.engine.releases import DownloadStopped, GitHubBusy, GitHubUnreachable, NotGitHubAnswer
from chrono_thumbnails.ui import app, leaving, settingswindow, updatewindows
from chrono_thumbnails.ui.fixedplaces import placed_size, reference_factor_for
from chrono_thumbnails.ui.programscale import scaled_size
from chrono_thumbnails.ui.settingswindow import FACTORY_RESET_BUTTON, SettingsWindow
from chrono_thumbnails.ui.updatewindows import UpdateWindow, Updates
from tests.ui.test_ui_windows import Chooses

# --- Version ------------------------------------------------------------
__version__ = "test_ui_general.py 3.1.158"

# --- Version history ----------------------------------------------------
# v3.1.158: Page Up and Page Down no longer move the UI scaling slider (D-039)
# v3.1.149: The factory reset warning of the requirements; a file that cannot be deleted is skipped (D-037)
# v3.1.148: The update in the steps of the requirements: Update downloaded, Installing update, Update complete, Stop and Cancel, no
#           question about a run; the texts of 11.7 (D-037)
# v3.1.147: Quarterly, Check Now, the language list and default, Page Up 5 %, --dark and --light, placed_size, the 1920 x 1080 screen (D-037)
# v3.0.144: Skip this update stands at the left, Update and Later at the right
# v3.0.141: On Linux an installed update offers Restart and Close; after Close a check shows Restart again (Q251); 24 above the buttons
# v3.0.134: Check for updates offers Never where it offered Off (the owner)
# v3.0.133: Tests run in Dutch too: a message box is answered by the role of its button; a test of the US English words is marked english_words (D-034)
# v3.0.131: An unknown update choice is reported where settings.json is read (D-034)
# v2.0.120: Initial release (D-032, Q223, Q228)

FOUND = updates.UpdateCheck(updates.AVAILABLE, "2.0.120", "2.0.121", "https://github.com/rob-vandenberg/chrono-thumbnails/releases/tag/2.0.121",
                            "chrono-thumbnails-2.0.121-amd64.deb", 1000)


@pytest.fixture(autouse=True)
def nothing_leaves() -> Iterator[None]:
    """No test really ends anything: what leaving asked for is put back after each test."""
    yield
    leaving.LEAVING.asked = False
    leaving.LEAVING.factory_reset = False
    leaving.LEAVING.setup = None


class FakeMainWindow:
    def __init__(self, busy: bool = False) -> None:
        self.busy = busy
        self.stopped = 0

    def isVisible(self) -> bool:  # noqa: N802 - Qt's name
        return True

    def running(self) -> bool:
        return self.busy

    def stop_for_leaving(self) -> None:
        self.stopped += 1


def general_window(qtbot: QtBot) -> SettingsWindow:
    save_profile(Profile("A"))
    window = SettingsWindow("A", load_settings(), None, GENERAL)
    qtbot.addWidget(window)
    return window


def answer_the_next_box(role: CMessageBox.ButtonRole) -> None:
    """The next message box that opens is answered with the button of this role, the same in every language (D-034)."""

    def answer() -> None:
        box = QApplication.activeModalWidget()
        if isinstance(box, CMessageBox):
            for button in box.buttons():
                if box.buttonRole(button) == role and isinstance(button, QPushButton):
                    button.click()
                    return
            box.reject()

    QTimer.singleShot(0, answer)


@pytest.mark.english_words
def test_check_for_updates_is_a_list_of_daily_weekly_monthly_quarterly_and_never_with_daily_first(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 7.1 and 11.1.1, section 6: Quarterly, and the button in title case (D-037)
    window = general_window(qtbot)
    box = window.editors["update_check"].widget
    assert isinstance(box, QComboBox)
    assert [box.itemText(index) for index in range(box.count())] == ["Daily", "Weekly", "Monthly", "Quarterly", "Never"]
    assert box.currentText() == "Daily"
    assert window.check_now_button.text() == "Check Now"


@pytest.mark.parametrize(("stored", "used"), [("weekly", "weekly"), ("quarterly", "quarterly"), ("off", "off"), ("hourly", UPDATES_DAILY), (7, UPDATES_DAILY)])
def test_a_stored_choice_that_is_none_of_the_four_is_reported_where_the_settings_are_read(stored: object, used: str) -> None:
    # D-034: never silently another choice; the default with a line for the person, where settings.json is read
    config_folder().mkdir(parents=True, exist_ok=True)
    (config_folder() / "settings.json").write_text(json.dumps({"program": {"update_check": stored}}), encoding="utf-8")
    settings = load_settings()
    assert settings.program.text("update_check") == used
    assert len(settings.problems) == (0 if stored == used else 1)  # a value it cannot use is said, never hidden


@pytest.mark.parametrize(("outcome", "said"), [
    (updates.UpdateCheck(updates.CURRENT, "2.0.120"), "You have the newest version, 2.0.120."),
    (updates.UpdateCheck(updates.NOT_INSTALLED, "2.0.120"),
     "This copy was not installed from a package, so it cannot update itself. It is version 2.0.120."),
    (GitHubUnreachable("no network"), updatewindows.COULD_NOT_REACH_TEXT),
])
@pytest.mark.english_words
def test_check_now_says_beside_it_what_it_found(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, outcome: object, said: str) -> None:
    def check(by_hand: bool) -> updates.UpdateCheck:
        assert by_hand  # Check now always checks, even when the setting is Off
        if isinstance(outcome, Exception):
            raise outcome
        assert isinstance(outcome, updates.UpdateCheck)
        return outcome

    monkeypatch.setattr(updates, "check", check)
    window = general_window(qtbot)
    window.check_now_button.click()
    assert window.check_answer.text() == updatewindows.CHECKING_TEXT
    qtbot.waitUntil(lambda: window.check_answer.text() == said, timeout=3000)


def test_the_automatic_check_stays_silent_when_it_fails_and_is_not_made_when_off(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[bool] = []

    def check(by_hand: bool) -> updates.UpdateCheck:
        asked.append(by_hand)
        raise GitHubUnreachable("no network")

    monkeypatch.setattr(updates, "check", check)
    said: list[str] = []
    off = Updates(FakeMainWindow(), lambda: "off")
    off.answered.connect(said.append)
    off.automatic()
    assert asked == []
    daily = Updates(FakeMainWindow(), lambda: UPDATES_DAILY)
    daily.answered.connect(said.append)
    daily.automatic()
    qtbot.waitUntil(lambda: asked == [False] and not daily.checking, timeout=3000)
    assert said == []


@pytest.mark.english_words
def test_the_offer_has_skip_this_update_update_and_close_with_update_as_default(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 11.4 step 1: the text names no program; Close only closes the dialog box (D-037)
    window = UpdateWindow(FOUND, FakeMainWindow())
    qtbot.addWidget(window)
    window.show()
    shown = [button.text() for button in window.buttons if button.isVisible()]
    assert shown == ["Skip This Update", "Update", "Close"] and window.update_button.isDefault()
    assert window.windowTitle() == "Update available"
    assert window.message.text() == "Version 2.0.121 is available. You have version 2.0.120."
    assert window.message.width() == 420  # the contents are 420 wide at 100 %
    window.close_button.click()
    assert not window.isVisible() and updates.read_state().skipped == ""


def test_skip_this_update_stands_at_the_left_edge_and_update_and_close_at_the_right(qtbot: QtBot) -> None:
    window = UpdateWindow(FOUND, FakeMainWindow())
    qtbot.addWidget(window)
    window.show()
    column = window.layout()
    assert column is not None
    margins = column.contentsMargins()
    skip, update, later = window.skip_button.geometry(), window.update_button.geometry(), window.close_button.geometry()
    assert skip.left() == margins.left()
    assert later.right() == window.width() - margins.right() - 1
    assert skip.right() < update.left() - 50 and update.right() < later.left()
    assert window.skip_button.nextInFocusChain() is window.update_button  # Tab goes in the order shown
    assert window.update_button.nextInFocusChain() is not window.skip_button


def test_skip_this_update_is_kept_so_the_automatic_check_does_not_offer_it_again(qtbot: QtBot) -> None:
    window = UpdateWindow(FOUND, FakeMainWindow())
    qtbot.addWidget(window)
    window.show()
    window.skip_button.click()
    assert updates.read_state().skipped == "2.0.121" and not window.isVisible()


def test_update_during_a_run_asks_nothing_and_the_run_goes_on(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # APPLICATION-REQUIREMENTS 11.4, a busy program: the job goes on while the update downloads (D-037)
    installs = Installs(monkeypatch, tmp_path)
    main_window = FakeMainWindow(busy=True)
    window = UpdateWindow(FOUND, main_window)
    qtbot.addWidget(window)
    window.show()
    window.update_button.click()
    qtbot.waitUntil(lambda: window.install_button.isVisible(), timeout=3000)
    assert installs.fetched == ["2.0.121"] and main_window.running() and installs.left == []


class Installs:
    """An update that downloads and installs at once, and a leave that is only written down."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        self.downloaded = updates.Downloaded(str(tmp_path / "chrono-thumbnails-2.0.121-amd64.deb"), "2.0.121", "0" * 64)
        self.fetched: list[str] = []
        self.installed: list[object] = []
        self.left: list[object] = []
        monkeypatch.setattr(updates, "fetch", self.fetch)
        self.answer: Exception | None = None  # what the system's installer does instead of installing
        monkeypatch.setattr(updates, "install_package", self.install)
        monkeypatch.setattr(updatewindows.sys, "platform", "linux")
        monkeypatch.setattr(updatewindows, "leave", self.leave)

    def fetch(self, version: str, *_rest: object) -> updates.Downloaded:
        self.fetched.append(version)
        return self.downloaded

    def install(self, downloaded: updates.Downloaded, cancelled: object) -> None:
        del cancelled
        if self.answer is not None:
            raise self.answer
        self.installed.append(downloaded)

    def leave(self, main_window: object, **_options: object) -> None:
        self.left.append(main_window)


@pytest.mark.english_words
def test_on_linux_update_downloads_then_install_installs_and_restart_or_later_follow(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch,
                                                                                  tmp_path: Path) -> None:
    # APPLICATION-REQUIREMENTS 11.4 steps 2 to 4: Update downloaded with Install and Close; Update complete with Restart and Later
    installs = Installs(monkeypatch, tmp_path)
    main_window = FakeMainWindow()
    window = UpdateWindow(FOUND, main_window)
    qtbot.addWidget(window)
    window.show()
    window.update_button.click()
    qtbot.waitUntil(lambda: window.install_button.isVisible(), timeout=3000)
    assert window.windowTitle() == "Update downloaded" and window.message.text() == "Version 2.0.121 was downloaded and verified."
    assert [button.text() for button in window.buttons if button.isVisible()] == ["Install", "Close"] and installs.installed == []
    window.install_button.click()
    qtbot.waitUntil(lambda: window.restart_button.isVisible(), timeout=3000)
    assert installs.installed == [installs.downloaded] and installs.left == []
    assert window.windowTitle() == "Update complete"
    assert window.message.text() == "Version 2.0.121 has been installed.\nRestart to use the new version."
    assert [button.text() for button in window.buttons if button.isVisible()] == ["Restart", "Later"] and window.restart_button.isDefault()
    window.restart_button.click()
    assert installs.left == [main_window]


def test_close_after_the_install_keeps_the_program_and_a_later_check_shows_restart_without_downloading_again(
        qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # the owner, Q251: the old version still runs, so a check finds the installed version again
    installs = Installs(monkeypatch, tmp_path)
    def check(by_hand: bool) -> updates.UpdateCheck:
        del by_hand
        return FOUND

    monkeypatch.setattr(updates, "check", check)
    checks = Updates(FakeMainWindow(), lambda: UPDATES_DAILY)
    said: list[str] = []
    checks.answered.connect(said.append)
    checks.check_now()
    qtbot.waitUntil(lambda: checks.window is not None, timeout=3000)
    assert checks.window is not None
    window = checks.window
    window.update_button.click()
    qtbot.waitUntil(lambda: window.install_button.isVisible(), timeout=3000)
    window.install_button.click()
    qtbot.waitUntil(lambda: window.restart_button.isVisible(), timeout=3000)
    window.later_button.click()  # Later closes only the dialog box (11.4 step 4.4)
    qtbot.waitUntil(lambda: checks.window is None, timeout=3000)
    assert installs.left == []
    checks.check_now()
    qtbot.waitUntil(lambda: checks.window is not None, timeout=3000)
    again = checks.window
    assert again is not None and again.restart_button.isVisible() and again.restart_button.isDefault()
    assert not again.update_button.isVisible() and installs.fetched == ["2.0.121"]
    assert said[-1] == updatewindows._(updatewindows.INSTALLED_TEXT).format(version="2.0.121")  # noqa: SLF001
    again.later_button.click()


def test_restart_during_a_run_ends_it_without_asking(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # APPLICATION-REQUIREMENTS 11.4, a busy program: Restart does what the person asked at once (D-037)
    installs = Installs(monkeypatch, tmp_path)
    main_window = FakeMainWindow(busy=True)
    window = UpdateWindow(FOUND, main_window, installed="2.0.121")
    qtbot.addWidget(window)
    window.show()
    window.restart_button.click()  # a question would wait for ever, and fail the test
    assert installs.left == [main_window]


@pytest.mark.parametrize("installed", ["", "2.0.121"])
def test_the_update_window_has_24_above_its_buttons(qtbot: QtBot, installed: str) -> None:
    # the application requirements, 2.5, at 100 %
    window = UpdateWindow(FOUND, FakeMainWindow(), installed=installed)
    qtbot.addWidget(window)
    window.show()
    above = [part for part in (window.message, window.notes, window.bar) if part.isVisible()][-1]
    button = window.restart_button if installed else window.update_button
    assert button.y() - (above.geometry().bottom() + 1) == 24


def test_delete_all_settings_deletes_the_settings_folder_and_nothing_else(tmp_path: Path) -> None:
    folder = tmp_path / "chrono-thumbnails"
    (folder / "profiles").mkdir(parents=True)
    (folder / "settings.json").write_text("{}", "utf-8")
    (folder / "profiles" / "A.json").write_text("{}", "utf-8")
    beside = tmp_path / "keep.txt"
    beside.write_text("mine", "utf-8")
    delete_all_settings(folder)
    assert not folder.exists() and beside.read_text("utf-8") == "mine"
    delete_all_settings(folder)  # a folder that is not there is already reset
    with pytest.raises(FactoryResetFailed):
        delete_all_settings(tmp_path)  # never a folder of another name


@pytest.mark.skipif(sys.platform == "win32", reason="a folder without write permission keeps its files on Linux")
def test_a_file_that_cannot_be_deleted_is_skipped_and_the_rest_is_deleted(tmp_path: Path) -> None:
    # APPLICATION-REQUIREMENTS 12.2.7 (D-037)
    folder = tmp_path / "chrono-thumbnails"
    locked = folder / "locked"
    locked.mkdir(parents=True)
    (locked / "kept.json").write_text("{}", "utf-8")
    (folder / "settings.json").write_text("{}", "utf-8")
    locked.chmod(0o500)  # its file cannot be deleted
    try:
        delete_all_settings(folder)  # no error
        assert not (folder / "settings.json").exists() and (locked / "kept.json").exists()
    finally:
        locked.chmod(0o700)


@pytest.mark.english_words
def test_factory_reset_warns_with_reset_at_the_left_and_cancel_at_the_right_and_cancel_deletes_nothing(
        qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # APPLICATION-REQUIREMENTS 12.1, also during a run: no line about it (D-037)
    window = general_window(qtbot)
    assert window.factory_reset_button.text() == FACTORY_RESET_BUTTON
    chooses = Chooses(monkeypatch, "cancel")
    window.factory_reset_button.click()
    assert chooses.asked == ["Factory reset"]
    assert chooses.texts == ["Every profile, template and setting will be deleted. Backup your data first if you want to keep them. "
                             "A factory reset cannot be undone."]
    assert chooses.buttons == [(["Reset"], ["Cancel"], "cancel")]
    assert not leaving.LEAVING.asked and config_folder().exists()


def test_factory_reset_deletes_every_setting_and_starts_the_program_again_once(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    window = general_window(qtbot)
    assert (config_folder() / "profiles").exists()
    started: list[list[str]] = []
    ended: list[bool] = []

    def restart(command: list[str]) -> None:
        started.append(command)

    monkeypatch.setattr(leaving, "restart", restart)
    monkeypatch.setattr(leaving, "end_the_process", lambda: ended.append(True))
    exits: list[int] = []
    monkeypatch.setattr(leaving.QApplication, "exit", exits.append)  # the test's own Qt keeps running for the tests after it
    Chooses(monkeypatch, "reset")
    window.factory_reset_button.click()
    assert leaving.LEAVING.asked and leaving.LEAVING.factory_reset and exits == [0]
    leaving.after_the_windows()  # what main() does once the event loop has ended
    assert not config_folder().exists() and len(started) == 1 and ended == [True]


@pytest.mark.skipif(sys.platform == "win32", reason="a folder without write permission keeps its files on Linux")
def test_a_factory_reset_that_skipped_a_file_still_starts_the_program_again_without_a_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    # APPLICATION-REQUIREMENTS 12.2.7 (D-037)
    locked = config_folder() / "locked"
    locked.mkdir(parents=True)
    (locked / "kept.json").write_text("{}", "utf-8")
    locked.chmod(0o500)  # its file cannot be deleted
    started: list[list[str]] = []
    monkeypatch.setattr(leaving, "restart", started.append)
    monkeypatch.setattr(leaving, "end_the_process", lambda: None)
    def warn(*_arguments: object) -> None:
        pytest.fail("a warning was shown")

    monkeypatch.setattr(leaving, "warn", warn)
    leaving.LEAVING.asked = True
    leaving.LEAVING.factory_reset = True
    try:
        leaving.after_the_windows()
    finally:
        locked.chmod(0o700)
    assert len(started) == 1 and (locked / "kept.json").exists()


@pytest.mark.skipif(sys.platform == "win32", reason="the waiter of Linux, /bin/sh")
def test_a_program_with_a_busy_thread_and_a_window_that_refuses_to_close_still_ends_and_starts_again(tmp_path: Path) -> None:
    # the owner: Denon Remote now and then did not end, so its new copy never started; this copy has a worker busy with a video and
    # a window that asks a question, as the main window does during a run, and still ends and starts the new copy (D-032)
    marker = tmp_path / "started again"
    program = tmp_path / "old_copy.py"
    program.write_text(f"""
import threading, time, sys
from concurrent.futures import ThreadPoolExecutor
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QWidget
from chrono_thumbnails.ui import leaving

class Refuses(QWidget):
    def closeEvent(self, event):
        event.ignore()  # as the question of Stop during a run

application = QApplication(sys.argv)
window = Refuses()
window.show()
pool = ThreadPoolExecutor(max_workers=1)
pool.submit(time.sleep, 120)  # a video still being made: Python waits for it before it ends
threading.Thread(target=time.sleep, args=(120,)).start()  # and a thread that is not a daemon
leaving.restart_command = lambda: [sys.executable, "-c", "open({str(marker)!r}, 'w').write('yes')"]
QTimer.singleShot(200, lambda: leaving.leave(None))
application.exec()
leaving.after_the_windows()
""", "utf-8")
    environment = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    old = subprocess.Popen([sys.executable, str(program)], env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        old.wait(timeout=15)
    finally:
        if old.poll() is None:
            old.kill()
    deadline = time.monotonic() + 10
    while not marker.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    assert old.returncode == 0 and marker.read_text("utf-8") == "yes"


@pytest.mark.english_words
def test_check_now_while_the_automatic_check_runs_still_answers(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # a reviewer of 2.0.120: the click said nothing while the automatic check was going
    def check(by_hand: bool) -> updates.UpdateCheck:
        assert by_hand
        return updates.UpdateCheck(updates.CURRENT, "2.0.120")

    monkeypatch.setattr(updates, "check", check)
    said: list[str] = []
    checks = Updates(FakeMainWindow(), lambda: UPDATES_DAILY)
    checks.answered.connect(said.append)
    checks.checking = True  # the automatic check is under way
    checks.check_now()
    assert said == [updatewindows.CHECKING_TEXT]
    checks._on_checked(updates.UpdateCheck(updates.CURRENT, "2.0.120"), False)  # the automatic check ends  # noqa: SLF001
    qtbot.waitUntil(lambda: said[-1] == "You have the newest version, 2.0.120.", timeout=3000)


def test_an_offer_found_by_check_now_stands_on_the_settings_window_so_it_can_be_used(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # a reviewer of 2.0.120: under a Settings window opened with exec(), the offer could not be clicked
    window = general_window(qtbot)
    monkeypatch.setattr(updatewindows.QApplication, "activeModalWidget", lambda: window)
    checks = Updates(FakeMainWindow(), lambda: UPDATES_DAILY)
    checks._on_checked(FOUND, True)  # noqa: SLF001
    assert checks.window is not None and checks.window.parentWidget() is window
    checks.window.later_button.click()


def test_a_failure_of_any_kind_during_the_install_shows_close_and_the_install_cannot_be_closed_halfway(qtbot: QtBot,
                                                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    # a reviewer of 2.0.120: an unexpected error left the window without buttons; closed while installing, the restart was lost
    window = UpdateWindow(FOUND, FakeMainWindow())
    qtbot.addWidget(window)
    window.show()
    window.busy = True
    window.reject()
    window.close()
    assert window.isVisible()  # Esc and the cross do nothing while it downloads or installs (11.4 steps 2.4 and 3.5)
    window._on_failed(RuntimeError("the system's installer went away"))  # noqa: SLF001
    assert window.close_button.isVisible() and not window.busy
    window.close_button.click()
    assert not window.isVisible()



def test_the_language_list_shows_the_language_in_use_first_and_has_no_hover(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 8.1.3 and 8.5 #8 (D-037)
    box = general_window(qtbot).editors["language"].widget
    assert isinstance(box, QComboBox)
    assert box.itemData(0) == language.in_use() and box.toolTip() == ""
    others = [box.itemText(index) for index in range(1, box.count())]
    assert others == sorted(others, key=str.casefold)


def test_restore_defaults_on_general_gives_the_computers_language(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # APPLICATION-REQUIREMENTS 8.1.9: Restore Defaults on General sets the default language, the computer's (D-037)
    monkeypatch.setattr(language, "_default", ["de"])
    def not_shown(key: str, value: object) -> None:  # the language itself is not switched here
        pass

    monkeypatch.setattr(settingswindow, "show_at_once", not_shown)
    window = general_window(qtbot)
    window.field_changed("language", "nl")
    Chooses(monkeypatch, "restore")
    window.defaults_button.click()
    assert window.current("language") == "de"


def test_the_arrow_keys_move_the_ui_scaling_one_step_of_5_and_page_up_and_page_down_not(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 10.2.7 (D-037); since 3.1.158 Page Up and Page Down go to another section (the owner, D-039)
    slider = general_window(qtbot).findChild(QSlider)
    assert isinstance(slider, QSlider)
    assert slider.singleStep() == 5
    value = slider.value()
    QApplication.sendEvent(slider, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_PageUp, Qt.KeyboardModifier.NoModifier))
    assert slider.value() == value


@pytest.mark.parametrize(("arguments", "theme"), [(["--dark"], "dark"), (["--light"], "light"), (["--light", "--dark"], "dark"),
                                                  ([], None), (["film.mp4"], None)])
def test_dark_and_light_on_the_command_line_give_the_theme_of_this_run(arguments: list[str], theme: str | None) -> None:
    # APPLICATION-REQUIREMENTS 9.3.8 (D-037)
    assert app.theme_for_this_run(arguments) == theme


def test_on_windows_the_language_the_setup_found_comes_first(tmp_path: Path) -> None:
    # APPLICATION-REQUIREMENTS 8.1.8: on Windows the language is chosen when the program is installed (D-037)
    (tmp_path / app.INSTALLED_LANGUAGE_FILE).write_text("nl-NL\n", encoding="utf-8")
    assert app.computer_language_names("win32", tmp_path)[0] == "nl-NL"
    assert app.computer_language_names("win32", tmp_path / "elsewhere")[:1] != ["nl-NL"]


def test_a_size_of_the_reference_software_grows_by_10_against_7_5_points() -> None:
    # APPLICATION-REQUIREMENTS 10.5.9: the program's own 10 points against 7.5, scaled once (D-037)
    assert reference_factor_for(QFont("Noto Sans", 10)) == pytest.approx(10 / 7.5)
    assert placed_size(75) == scaled_size(100)


def test_the_tests_have_a_screen_of_1920_by_1080() -> None:
    # APPLICATION-REQUIREMENTS 10.8 #19: large scales are not clamped by a small test screen (D-037)
    screen = QApplication.primaryScreen()
    assert screen is not None and (screen.geometry().width(), screen.geometry().height()) == (1920, 1080)


def test_quarterly_checks_every_90_days() -> None:
    assert updates.INTERVAL_SECONDS[UPDATES_QUARTERLY] == 90 * 86_400


class HeldDownload:
    """A download that goes on until the test stops it, as a person does with Stop."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(updates, "fetch", self.fetch)

    @staticmethod
    def fetch(version: str, folder: Path, progress: object, stopped: Callable[[], bool], *_rest: object) -> updates.Downloaded:
        while not stopped():
            time.sleep(0.01)
        raise DownloadStopped("stopped")


@pytest.mark.english_words
def test_stop_ends_the_download_and_says_it_was_stopped(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # APPLICATION-REQUIREMENTS 11.4 step 2: only Stop; Esc and the cross do nothing; Download stopped with only Close (D-037)
    HeldDownload(monkeypatch)
    window = UpdateWindow(FOUND, FakeMainWindow())
    qtbot.addWidget(window)
    window.show()
    window.update_button.click()
    assert [button.text() for button in window.buttons if button.isVisible()] == ["Stop"]
    assert window.message.text() == "Downloading version 2.0.121"
    window.reject()
    window.close()
    assert window.isVisible()
    chooses = Chooses(monkeypatch, "close")
    window.stop_button.click()
    qtbot.waitUntil(lambda: chooses.asked == ["Download stopped"], timeout=3000)
    assert chooses.texts == ["The download has been stopped.\nThe partially downloaded file has been removed."]
    assert chooses.buttons == [([], ["Close"], "close")] and not window.isVisible()


@pytest.mark.english_words
def test_a_cancelled_installation_says_so_and_a_refused_password_offers_install_again(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch,
                                                                                     tmp_path: Path) -> None:
    # APPLICATION-REQUIREMENTS 11.4 step 3 (D-037)
    installs = Installs(monkeypatch, tmp_path)
    window = UpdateWindow(FOUND, FakeMainWindow())
    qtbot.addWidget(window)
    window.show()
    window.update_button.click()
    qtbot.waitUntil(lambda: window.install_button.isVisible(), timeout=3000)
    installs.answer = updates.PasswordRefused(updates.PASSWORD_REFUSED_TEXT)
    window.install_button.click()
    qtbot.waitUntil(lambda: window.install_button.isVisible(), timeout=3000)
    assert window.message.text() == "The update was not installed. Choose Install to try again."
    installs.answer = updates.InstallCancelled("cancelled")
    chooses = Chooses(monkeypatch, "close")
    window.install_button.click()
    qtbot.waitUntil(lambda: chooses.asked == ["Installation cancelled"], timeout=3000)
    assert chooses.texts == ["The installation has been cancelled.\nThe update has not been installed."] and not window.isVisible()


def test_while_it_installs_only_cancel_shows_and_it_asks_the_installer_to_stop(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch,
                                                                               tmp_path: Path) -> None:
    Installs(monkeypatch, tmp_path)
    asked: list[bool] = []

    def install(downloaded: updates.Downloaded, cancelled: Callable[[], bool]) -> None:
        while not cancelled():
            time.sleep(0.01)
        asked.append(True)
        raise updates.InstallCancelled("cancelled")

    monkeypatch.setattr(updates, "install_package", install)
    Chooses(monkeypatch, "close")
    window = UpdateWindow(FOUND, FakeMainWindow())
    qtbot.addWidget(window)
    window.show()
    window.update_button.click()
    qtbot.waitUntil(lambda: window.install_button.isVisible(), timeout=3000)
    window.install_button.click()
    assert [button for button in window.buttons if button.isVisible()] == [window.cancel_button]
    window.close()
    assert window.isVisible()
    window.cancel_button.click()
    qtbot.waitUntil(lambda: asked == [True] and not window.isVisible(), timeout=3000)


def test_on_windows_install_closes_the_program_and_runs_the_setup(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # APPLICATION-REQUIREMENTS 11.4 step 3, Windows (D-037)
    installs = Installs(monkeypatch, tmp_path)
    monkeypatch.setattr(updatewindows.sys, "platform", "win32")
    main_window = FakeMainWindow()
    window = UpdateWindow(FOUND, main_window)
    qtbot.addWidget(window)
    window.show()
    window.update_button.click()
    qtbot.waitUntil(lambda: window.install_button.isVisible(), timeout=3000)
    window.install_button.click()
    assert installs.left == [main_window] and installs.installed == []


@pytest.mark.parametrize(("error", "said"), [
    (NotGitHubAnswer("a sign-in page"), "GitHub could not be reached: the answer was not GitHub's. Try again later."),
    (GitHubBusy("busy", 503), "GitHub did not answer the question (error 503). Try again later."),
    (GitHubUnreachable("no network"), "GitHub could not be reached. Is this computer connected to the internet?")])
@pytest.mark.english_words
def test_a_failed_check_says_the_texts_of_the_requirements(error: Exception, said: str) -> None:
    # APPLICATION-REQUIREMENTS 11.7 texts 3 to 5 (D-037)
    assert updatewindows.answer_of(error) == said
