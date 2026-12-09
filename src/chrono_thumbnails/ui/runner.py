"""Runs work on many videos in the background and tells the window through Qt signals, which Qt delivers in the window's thread.
Used for making sheets and for reading the lengths of the videos in the queue."""
import threading
from collections.abc import Callable, Sequence

from PySide6.QtCore import QObject, Signal

from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.engine.jobs import CANCELLED_JOB, RunSignal, run_jobs

# --- Version ------------------------------------------------------------
__version__ = "runner.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: A cancelled job reaches the window as CANCELLED_JOB, never as a word (D-034)
# v1.0.73: A run can be held and let go again, for Stop (D-018 item 15)
# v0.0.61: A video by web address too (D-027)
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial

type Work = Callable[[Video, threading.Event, "BackgroundRun"], object]


class BackgroundRun(QObject):
    """One run over a list of videos. `work` gets the video, the cancel signal and this run, so it can report progress."""
    started = Signal(str)  # video
    progress = Signal(str, int, int)  # video, done, in all
    finished = Signal(str, object, str)  # video, the work's result (None on failure), the reason of a failure ("" on success)
    all_done = Signal()

    def __init__(self, paths: Sequence[Video], work: Work, parallel: int) -> None:
        super().__init__()  # owned by no window: its thread keeps it alive until the run ends, also when the window is gone
        self._paths = paths
        self._work = work
        self._parallel = parallel
        self.cancelled = RunSignal()  # cancelled, and able to hold the workers while Stop asks (D-018 item 15)
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="background-run", daemon=True)
        self._thread.start()

    def cancel(self) -> None:
        self.cancelled.set()

    def hold(self) -> None:
        """Holds the run: no new video starts and every worker waits at its next step."""
        self.cancelled.hold()

    def go(self) -> None:
        """Lets a held run go on where it stands."""
        self.cancelled.go()

    @property
    def held(self) -> bool:
        return self.cancelled.held

    def wait(self, seconds: float) -> bool:
        """True when the run ended within the time."""
        if self._thread is not None:
            self._thread.join(seconds)
            return not self._thread.is_alive()
        return True

    def _one(self, path: Video, cancelled: threading.Event) -> object:
        self.started.emit(str(path))
        return self._work(path, cancelled, self)

    def _run(self) -> None:
        try:
            for result in run_jobs(self._paths, self._one, self._parallel, self.cancelled):
                self.finished.emit(str(result.path), CANCELLED_JOB if result.cancelled else result.value, result.error or "")
        finally:
            self.all_done.emit()
