"""Runs ffprobe and ffmpeg, the programs that read and decode the videos (decision D-011). A program that is missing, fails, hangs or
prints nonsense gives a ToolError for that one call, never a crash; the message is written for the person."""
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.engine.jobs import Cancelled
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "tools.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: CREATE_NO_WINDOW and CREATE_NEW_PROCESS_GROUP named once (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.64: A stopped program that does not end within 5 s is given up on, so Cancel never hangs
# v0.0.63: Cancel stops a running ffprobe or ffmpeg at once; a web address fails after 30 s without data and has 600 s per call
#          (D-027)
# v0.0.61: A web address reaches ffprobe and ffmpeg exactly as given (D-027)
# v0.0.51: ffprobe and ffmpeg next to the program's executable come first, then the PATH (D-021)
# v0.0.37: On Windows ffprobe and ffmpeg open no console window
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial: one call of ffprobe or ffmpeg with a time limit, its output as bytes

TIME_LIMIT_SECONDS: float = 60.0  # one probe or one frame of a healthy file takes well under a second
WEB_TIME_LIMIT_SECONDS: float = 600.0  # one call for a web address: a slow server is no broken file (D-027)
WEB_STALL_MICROSECONDS: int = 30_000_000  # a web address that sends no data for 30 s fails that call (ffmpeg's -rw_timeout, D-027)
CANCEL_CHECK_SECONDS: float = 0.1  # how often a running call looks whether the run was cancelled
CREATE_NO_WINDOW: int = 0x08000000  # Windows' process creation flags, named as Windows names them
CREATE_NEW_PROCESS_GROUP: int = 0x00000200
# Windows opens a console window for every call of a console program unless told not to (CREATE_NO_WINDOW); elsewhere 0
NO_WINDOW: int = CREATE_NO_WINDOW if sys.platform == "win32" else 0


class ToolError(Exception):
    """A call of ffprobe or ffmpeg did not give a result: the reason is in the message."""


def tool_path(name: str) -> str:
    """The program's own copy first, next to its executable (the Windows setup puts ffmpeg there when the computer has none,
    D-021); else the one on the PATH."""
    own = Path(sys.executable).parent / (f"{name}.exe" if sys.platform == "win32" else name)  # not resolved: a venv's python is a link
    if own.is_file():
        return str(own)
    found = shutil.which(name)
    if found is None:
        raise ToolError(_('{name} is not installed; Chrono Thumbnails needs it to read videos').format(name=name))
    return found


KILL_WAIT_SECONDS: float = 5.0  # how long a stopped program may take to end before it is given up on


def run_tool(name: str, arguments: list[str], time_limit_seconds: float = TIME_LIMIT_SECONDS,
             cancelled: threading.Event | None = None) -> bytes:
    """The standard output of one call. Every argument goes to the program as it is: no shell is involved. When `cancelled` is set
    while the program runs, the program is stopped at once and Cancelled is raised (D-027)."""
    try:
        process = subprocess.Popen([tool_path(name), *arguments], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    except OSError as error:
        raise ToolError(_('{name} could not be started ({value})').format(name=name, value=error.strerror or type(error).__name__)) from None
    deadline = time.monotonic() + time_limit_seconds
    while True:
        try:
            stdout, stderr = process.communicate(timeout=max(0.0, min(CANCEL_CHECK_SECONDS, deadline - time.monotonic())))
            break
        except subprocess.TimeoutExpired:
            stopped = cancelled is not None and cancelled.is_set()
            if stopped or time.monotonic() >= deadline:
                process.kill()
                try:
                    process.communicate(timeout=KILL_WAIT_SECONDS)
                except subprocess.TimeoutExpired:
                    pass  # stuck in a read the system does not interrupt: given up on, so Cancel and the run still end
                if stopped:
                    raise Cancelled from None
                raise ToolError(_('{name} did not finish within {time_limit_seconds:g} seconds').format(name=name, time_limit_seconds=time_limit_seconds)) from None
    if process.returncode != 0:
        last_line = next((line for line in reversed(stderr.decode("utf-8", "replace").splitlines()) if line.strip()), "")
        if last_line:
            raise ToolError(_('{name} could not read the file: {reason}').format(name=name, reason=last_line.strip()))
        raise ToolError(_('{name} could not read the file').format(name=name))
    return stdout


def input_argument(video: Video) -> str:
    """A video as ffmpeg's input: a file name with "file:", which keeps a name that starts with "-" or holds ":" from being read as an
    option or a protocol; a web address exactly as given, which always starts with its protocol (D-027)."""
    if not isinstance(video, Path):
        return video.address
    return "file:" + str(video.resolve())


def input_options(video: Video) -> list[str]:
    """The options that go before a video's input: none for a file; for a web address a limit on the time without data, so a stalled
    server fails that call after 30 s (D-027)."""
    return [] if isinstance(video, Path) else ["-rw_timeout", str(WEB_STALL_MICROSECONDS)]


def time_limit(video: Video) -> float:
    """The time one call may take: 60 s for a file, 600 s for a web address, which a slow server sends slowly (D-027)."""
    return TIME_LIMIT_SECONDS if isinstance(video, Path) else WEB_TIME_LIMIT_SECONDS
