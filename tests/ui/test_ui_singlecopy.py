import itertools
import os

from PySide6.QtNetwork import QLocalServer
from pytestqt.qtbot import QtBot

from chrono_thumbnails.ui import singlecopy
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.singlecopy import SingleCopy, tell_running_copy

# --- Version ------------------------------------------------------------
__version__ = "test_ui_singlecopy.py 0.0.19"

# --- Version history ----------------------------------------------------
# v0.0.19: Initial: one copy at a time (D-019)

NUMBERS = itertools.count()


def unique_name() -> str:
    """A socket name of this test run alone, so a test never reaches the person's running program."""
    return f"chrono-thumbnails-test-{os.getpid()}-{next(NUMBERS)}"


def test_the_socket_name_is_per_user_and_holds_only_safe_characters() -> None:
    name = singlecopy.socket_name()
    assert name.startswith("chrono-thumbnails-") and all(character.isalnum() or character in "_.-" for character in name)


def test_with_no_copy_running_a_start_goes_on(qtbot: QtBot) -> None:
    assert not tell_running_copy(unique_name())


def test_a_second_start_brings_the_running_copy_forward(qtbot: QtBot) -> None:
    name = unique_name()
    called: list[str] = []
    running = SingleCopy(name, lambda: called.append("forward"))
    try:
        assert running.listening()
        assert tell_running_copy(name)
        qtbot.waitUntil(lambda: called == ["forward"], timeout=5000)
    finally:
        running.close()
    assert not tell_running_copy(name)  # a closed copy no longer answers


def test_a_socket_left_by_a_crash_does_not_block_the_next_copy(qtbot: QtBot) -> None:
    name = unique_name()
    crashed = QLocalServer()
    assert crashed.listen(name)
    crashed.close()  # a closed server stands in for one that died; its socket file may stay behind
    called: list[str] = []
    running = SingleCopy(name, lambda: called.append("forward"))
    try:
        assert running.listening() and tell_running_copy(name)
        qtbot.waitUntil(lambda: called == ["forward"], timeout=5000)
    finally:
        running.close()


def test_coming_forward_restores_a_minimized_window(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    window.showMinimized()
    window.come_forward()
    assert not window.isMinimized() and window.isVisible()
