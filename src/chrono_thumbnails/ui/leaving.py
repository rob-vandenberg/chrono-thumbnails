"""How the program ends for an update or a factory reset, and starts again (D-032). It never asks a window to close and waits for an
answer: a window that asks a question or hides itself would keep the program running, and the waiter that starts the new copy would
wait for nothing (the owner: Denon Remote did that now and then). A busy run is stopped first, its ffmpeg processes with it; the main
window keeps its places and settings; then the event loop ends and the process ends at once, whatever thread is still busy."""
import os
import sys
from dataclasses import dataclass
from typing import Protocol

from PySide6.QtWidgets import QApplication

from chrono_thumbnails.engine.factoryreset import FactoryResetFailed, delete_all_settings
from chrono_thumbnails.engine.updates import Downloaded, UpdateFailed, restart, restart_command, start_setup
from chrono_thumbnails.core.language import N_, _
from chrono_thumbnails.ui.ownwindows import warn

# --- Version ------------------------------------------------------------
__version__ = "leaving.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: A comment says why LEAVING is module-wide (D-034)
# v3.0.130: Its warnings are dialog boxes of a fixed size (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.120: Initial release (D-032)

NOT_RESET_TITLE: str = N_("Factory reset")
NOT_RESET_TEXT: str = N_("Not every setting could be deleted, so Chrono Thumbnails did not start again.\n\n{path}\n{reason}")
NOT_STARTED_TEXT: str = N_("The update could not be started: {reason}")


@dataclass
class Leaving:
    """What happens once the windows are gone; nothing at all while the program runs as usual."""

    asked: bool = False
    factory_reset: bool = False
    setup: Downloaded | None = None  # Windows: the checked setup, run once this program has ended


# module-wide, because leave() is called from windows that are gone before main() reads it after application.exec()
LEAVING = Leaving()


class LeavesTheProgram(Protocol):
    """The part of the main window this needs: a busy run stopped without a question, and the places and settings kept."""

    def stop_for_leaving(self) -> None: ...


def leave(main_window: LeavesTheProgram | None, factory_reset: bool = False, setup: Downloaded | None = None) -> None:
    """End the program to start it again: after an update (installed already, or the Windows setup still to run) or a factory reset."""
    LEAVING.asked = True
    LEAVING.factory_reset = factory_reset
    LEAVING.setup = setup
    if main_window is not None:
        main_window.stop_for_leaving()
    QApplication.exit(0)  # ends every event loop, a window's own included, without asking any window


def after_the_windows() -> None:
    """Called by main() once the event loop has ended: the factory reset, the restart or the Windows setup, then the end of the process,
    at once. Nothing happens when the program was simply closed."""
    if not LEAVING.asked:
        return
    started_again = True
    if LEAVING.factory_reset:
        try:
            delete_all_settings()
        except FactoryResetFailed as error:
            warn(None, _(NOT_RESET_TITLE), _(NOT_RESET_TEXT).format(path=str(error.path), reason=error.reason))
            started_again = False
    if started_again:
        try:
            if LEAVING.setup is not None:
                start_setup(LEAVING.setup)  # Windows: the setup opens Chrono Thumbnails again when it is done
            else:
                restart(restart_command())
        except (UpdateFailed, OSError) as error:
            warn(None, _(NOT_RESET_TITLE) if LEAVING.factory_reset else _("Update"), _(NOT_STARTED_TEXT).format(reason=str(error)))
    end_the_process()


def end_the_process() -> None:
    """The process ends now: no worker thread still busy with a video and no ffmpeg it waits for can hold it (Python waits for the
    threads of a pool before it ends). Everything that had to be kept was kept before this."""
    for stream in (sys.stdout, sys.stderr):
        if stream is not None:  # a windowed program on Windows has none
            stream.flush()
    os._exit(0)
