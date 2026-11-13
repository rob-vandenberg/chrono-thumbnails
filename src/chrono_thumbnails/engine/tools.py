"""Runs ffprobe and ffmpeg, the programs that read and decode the videos (decision D-011). A program that is missing, fails, hangs or
prints nonsense gives a ToolError for that one call, never a crash; the message is written for the person."""
import shutil
import subprocess
import sys
from pathlib import Path

from chrono_thumbnails.core.webaddress import Video

# --- Version ------------------------------------------------------------
__version__ = "tools.py 0.0.61"

# --- Version history ----------------------------------------------------
# v0.0.61: A web address reaches ffprobe and ffmpeg exactly as given (D-027)
# v0.0.51: ffprobe and ffmpeg next to the program's executable come first, then the PATH (D-021)
# v0.0.37: On Windows ffprobe and ffmpeg open no console window
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial: one call of ffprobe or ffmpeg with a time limit, its output as bytes

TIME_LIMIT_SECONDS: float = 60.0  # one probe or one frame of a healthy file takes well under a second
# Windows opens a console window for every call of a console program unless told not to (CREATE_NO_WINDOW); elsewhere 0
NO_WINDOW: int = 0x08000000 if sys.platform == "win32" else 0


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
        raise ToolError(f"{name} is not installed; Chrono Thumbnails needs it to read videos")
    return found


def run_tool(name: str, arguments: list[str], time_limit_seconds: float = TIME_LIMIT_SECONDS) -> bytes:
    """The standard output of one call. Every argument goes to the program as it is: no shell is involved."""
    try:
        result = subprocess.run([tool_path(name), *arguments], capture_output=True, timeout=time_limit_seconds, stdin=subprocess.DEVNULL,
                                creationflags=NO_WINDOW)
    except subprocess.TimeoutExpired:
        raise ToolError(f"{name} did not finish within {time_limit_seconds:g} seconds") from None
    except OSError as error:
        raise ToolError(f"{name} could not be started ({error.strerror or type(error).__name__})") from None
    if result.returncode != 0:
        last_line = next((line for line in reversed(result.stderr.decode("utf-8", "replace").splitlines()) if line.strip()), "")
        raise ToolError(f"{name} could not read the file{': ' + last_line.strip() if last_line else ''}")
    return result.stdout


def input_argument(video: Video) -> str:
    """A video as ffmpeg's input: a file name with "file:", which keeps a name that starts with "-" or holds ":" from being read as an
    option or a protocol; a web address exactly as given, which always starts with its protocol (D-027)."""
    if not isinstance(video, Path):
        return video.address
    return "file:" + str(video.resolve())
