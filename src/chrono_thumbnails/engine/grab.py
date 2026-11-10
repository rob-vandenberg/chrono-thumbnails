"""Takes one frame of a video with ffmpeg, upright and at the asked size (decision D-005).

ffmpeg jumps to the position before it opens the decoder (-ss before -i), so a frame late in a long video costs no more than an early
one. ffmpeg turns the frame upright itself from the rotation stored in the file, before it scales it, so the size asked for is the
upright size. The frame comes back as raw RGB, ready for the window layer to draw without another decode.
"""
import math
from dataclasses import dataclass
from pathlib import Path

from chrono_thumbnails.engine.tools import ToolError, input_argument, run_tool

# --- Version ------------------------------------------------------------
__version__ = "grab.py 0.0.3"

# --- Version history ----------------------------------------------------
# v0.0.3: The project is called Chrono Thumbnails
# v0.0.2: The position is rounded down to a millisecond, so the last one never passes the last frame
# v0.0.1: Initial: one frame as raw RGB, upright, at the asked size


@dataclass(frozen=True)
class Frame:
    position_seconds: float
    width: int
    height: int
    rgb: bytes  # width * height * 3 bytes, row by row from the top left

    def __repr__(self) -> str:
        return f"Frame(position_seconds={self.position_seconds!r}, width={self.width}, height={self.height})"


def milliseconds_down(position_seconds: float) -> str:
    """The position for ffmpeg, rounded down to a millisecond: rounded up, the last position could pass the last frame."""
    return f"{math.floor(max(0.0, position_seconds) * 1000) / 1000:.3f}"


def grab_frame(path: Path, stream_index: int, position_seconds: float, width: int, height: int) -> Frame:
    """Raises ToolError when ffmpeg gives no complete frame at that position."""
    if width < 1 or height < 1:
        raise ValueError(f"a frame must be at least 1 x 1 pixels, not {width} x {height}")
    output = run_tool("ffmpeg", [
        "-v", "error", "-nostdin",
        "-ss", milliseconds_down(position_seconds), "-i", input_argument(path),
        "-map", f"0:{stream_index}", "-frames:v", "1",
        "-vf", f"scale={width}:{height}",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ])
    if len(output) != width * height * 3:
        raise ToolError(f"ffmpeg gave no frame at {position_seconds:.1f} seconds")
    return Frame(position_seconds, width, height, output)
