"""Works on several videos at the same time (decision D-011). Each video is one job in a thread of its own; the heavy work is done by
ffmpeg in a process of its own, so the jobs really run side by side on the processor cores. A job that fails gives an error for that
video only. A cancel lets running jobs stop at their next step and starts no new one.
"""
import threading
from collections.abc import Callable, Iterator
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path

# --- Version ------------------------------------------------------------
__version__ = "jobs.py 0.0.1"

# --- Version history ----------------------------------------------------
# v0.0.1: Initial


class Cancelled(Exception):
    """A job stopped because the person cancelled the run."""


@dataclass(frozen=True)
class JobResult[T]:
    path: Path
    value: T | None  # the result when the job succeeded
    error: str | None  # the reason for the person when it did not


def run_jobs[T](paths: list[Path], work: Callable[[Path, threading.Event], T], parallel: int, cancelled: threading.Event) -> Iterator[JobResult[T]]:
    """A result per started video, in the order they finish. `work` gets the cancel signal so it can stop between its steps by raising
    Cancelled. After a cancel no new video starts; videos never started give no result."""
    if parallel < 1:
        raise ValueError(f"at least 1 video at the same time, not {parallel}")

    def one(path: Path) -> JobResult[T]:
        try:
            return JobResult(path, work(path, cancelled), None)
        except Cancelled:
            return JobResult(path, None, "cancelled")
        except Exception as error:  # noqa: BLE001 - any failure of one video stays with that video
            return JobResult(path, None, str(error) or type(error).__name__)

    waiting = list(reversed(paths))
    with ThreadPoolExecutor(max_workers=parallel, thread_name_prefix="video-job") as pool:
        running: set[Future[JobResult[T]]] = set()
        while waiting or running:
            while waiting and len(running) < parallel and not cancelled.is_set():
                running.add(pool.submit(one, waiting.pop()))
            if not running:
                return
            done, running = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                yield future.result()
