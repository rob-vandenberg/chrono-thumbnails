"""Works on several videos at the same time (decision D-011). Each video is one job in a thread of its own; the heavy work is done by
ffmpeg in a process of its own, so the jobs really run side by side on the processor cores. A job that fails gives an error for that
video only. A cancel lets running jobs stop at their next step and starts no new one.
"""
import sys
import threading
import traceback
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from typing import Protocol, override, runtime_checkable

from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "jobs.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: A cancelled job says so in a field of its own, never by the word "cancelled" in its reason (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v1.0.73: The run signal can hold the workers between their steps and let them go on again, and tells what watches it
#          (the clock of one sheet), so no time limit counts the held time (D-018 item 15)
# v0.0.61: A job is a video file or a video by web address (D-027)
# v0.0.1: Initial


# the kinds of error that are a fault of the program, not of the video: their traceback is printed, not only their line (D-034)
PROGRAM_FAULTS = (TypeError, AttributeError, KeyError, IndexError, NameError, AssertionError, ZeroDivisionError)


class Cancelled(Exception):
    """A job stopped because the person cancelled the run."""


@runtime_checkable
class Holdable(Protocol):
    """A signal that can hold its workers; a plain threading.Event cannot, and then nothing waits."""

    def wait_while_held(self) -> None: ...


class RunSignal(threading.Event):
    """The signal of one run: set means cancelled, as a plain event does, and on top of that the run can be held. A held run
    starts no new video and every worker waits at its next step until the run goes on again (D-018 item 15)."""

    def __init__(self) -> None:
        super().__init__()
        self._going = threading.Event()
        self._going.set()  # a run goes until it is held
        self._watchers: list[Callable[[bool], None]] = []  # told when the run is held and when it goes on, for the sheet's clock
        self._watchers_lock = threading.Lock()

    @override
    def set(self) -> None:
        """Cancels the run, and lets it go, so a worker waiting on the hold never stays there after a cancel."""
        super().set()
        self._going.set()

    def hold(self) -> None:
        """Holds the run: every worker stops at its next step."""
        self._going.clear()
        if self.is_set():  # a cancel of this very moment: a cancelled run is never left held
            self._going.set()
        self._tell(held=True)

    def go(self) -> None:
        """Lets a held run go on exactly where its workers stand."""
        self._going.set()
        self._tell(held=False)

    def watch(self, listener: Callable[[bool], None]) -> None:
        """Asks to be told when this run is held (True) and when it goes on again (False)."""
        with self._watchers_lock:
            self._watchers.append(listener)

    def unwatch(self, listener: Callable[[bool], None]) -> None:
        with self._watchers_lock:
            if listener in self._watchers:
                self._watchers.remove(listener)

    def _tell(self, held: bool) -> None:
        with self._watchers_lock:
            watchers = list(self._watchers)
        for listener in watchers:
            listener(held)

    @property
    def held(self) -> bool:
        return not self._going.is_set()

    def wait_while_held(self) -> None:
        self._going.wait()


def watch_hold(signal: threading.Event | None, listener: Callable[[bool], None]) -> None:
    """Asks the run's signal to tell this listener when the run is held and when it goes on; a signal that cannot be held tells
    nothing, so the listener simply never hears from it."""
    if isinstance(signal, RunSignal):
        signal.watch(listener)


def unwatch_hold(signal: threading.Event | None, listener: Callable[[bool], None]) -> None:
    if isinstance(signal, RunSignal):
        signal.unwatch(listener)


def is_held(signal: threading.Event | None) -> bool:
    """True while this run stands held; a signal that cannot be held is never held."""
    return isinstance(signal, RunSignal) and signal.held


def wait_while_held(signal: threading.Event | None) -> None:
    """A worker's step point: waits here while the run is held and goes on at once when it is not. Whether the run was
    cancelled is asked as before, next to this call."""
    if isinstance(signal, Holdable):
        signal.wait_while_held()


class CancelledJob:
    """What a job that the person cancelled gives in place of its result: told by its kind, never by the words of a message (D-034)."""


CANCELLED_JOB = CancelledJob()


@dataclass(frozen=True)
class JobResult[T]:
    path: Video
    value: T | None  # the result when the job succeeded
    error: str | None  # the reason for the person when it did not
    cancelled: bool = False  # the person cancelled it: no result, and no reason either


def run_jobs[K: Video, T](paths: Sequence[K], work: Callable[[K, threading.Event], T], parallel: int, cancelled: threading.Event) -> Iterator[JobResult[T]]:
    """A result per started video, in the order they finish. `work` gets the cancel signal so it can stop between its steps by raising
    Cancelled. After a cancel no new video starts; videos never started give no result."""
    if parallel < 1:
        raise ValueError(_('at least 1 video at the same time, not {parallel}').format(parallel=parallel))

    def one(path: K) -> JobResult[T]:
        try:
            return JobResult(path, work(path, cancelled), None)
        except Cancelled:
            return JobResult(path, None, None, cancelled=True)
        except Exception as error:  # noqa: BLE001 - any failure of one video stays with that video
            if isinstance(error, PROGRAM_FAULTS):  # the person sees the same line; the cause goes where a fault of the program is looked for
                traceback.print_exception(error, file=sys.stderr)
            return JobResult(path, None, str(error) or type(error).__name__)

    waiting = list(reversed(paths))
    with ThreadPoolExecutor(max_workers=parallel, thread_name_prefix="video-job") as pool:
        running: set[Future[JobResult[T]]] = set()
        while waiting or running:
            while waiting and len(running) < parallel and not cancelled.is_set():
                wait_while_held(cancelled)  # a held run starts no new video (D-018 item 15)
                if cancelled.is_set():
                    break
                running.add(pool.submit(one, waiting.pop()))
            if not running:
                return
            done, running = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                yield future.result()
