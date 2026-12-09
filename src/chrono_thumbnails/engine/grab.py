"""Takes one frame of a video with ffmpeg, upright and at the asked size (decision D-005).

ffmpeg jumps to the position before it opens the decoder (-ss before -i), so a frame late in a long video costs no more than an early
one. ffmpeg turns the frame upright itself from the rotation stored in the file, before it scales it, so the size asked for is the
upright size. The frame comes back as raw RGB, ready for the window layer to draw without another decode.
"""
import math
import threading
from dataclasses import dataclass
from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.engine.tools import ToolError, input_argument, input_options, run_tool, time_limit
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "grab.py 2.0.121"

# --- Version history ----------------------------------------------------
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.63: A web address fails after 30 s without data and has 600 s per call; Cancel stops ffmpeg at once (D-027)
# v0.0.61: A video by web address too (D-027)
# v0.0.58: A frame of one colour is recognised, for "Try substituting for any color frames" (D-024)
# v0.0.49: A turn that is no quarter turn: the whole frame is turned inside the box around it, no corner cut off (D-005)
# v0.0.47: When the jump to the position gives no frame (an MPEG-TS file with few keyframes), an earlier jump and decoding forward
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


SINGLE_COLOUR_TOLERANCE: int = 24  # of 255: a frame whose red, green and blue each vary less than this counts as one colour


def is_single_colour(frame: Frame, tolerance: int = SINGLE_COLOUR_TOLERANCE) -> bool:
    """True for a frame of one colour, black, white or any other, within the tolerance per colour channel (D-024). The frame is
    already scaled down, which smooths the noise of the compression."""
    for channel in range(3):
        values = frame.rgb[channel::3]
        if values and max(values) - min(values) > tolerance:
            return False
    return True


FIRST_STEP_BACK_SECONDS: float = 10.0  # when the jump gives no frame: jump this far before the position, then twice as far, ...
LAST_STEP_BACK_SECONDS: float = 80.0  # ... up to this far: keyframes further apart are not normal, and a frame that does not exist
#                                       (a damaged file longer on paper than in fact) then fails after a few quick tries, not minutes


def _milliseconds(seconds: float) -> int:
    return math.floor(max(0.0, seconds) * 1000)


def _run_grab(path: Video, stream_index: int, jump_milliseconds: int, forward_milliseconds: int, width: int, height: int,
              odd_rotation_clockwise: float | None, cancelled: threading.Event | None) -> bytes:
    """ffmpeg jumps to `jump` before it opens the decoder, then decodes `forward` further to the frame."""
    forward = ["-ss", f"{forward_milliseconds / 1000:.3f}"] if forward_milliseconds > 0 else []
    turn: list[str] = []
    picture = f"scale={width}:{height}"
    if odd_rotation_clockwise is not None:  # ffmpeg's own turn keeps the frame's size and cuts off the corners: the box around it
        angle = f"{odd_rotation_clockwise:.4f}*PI/180"
        turn = ["-noautorotate"]
        picture = f"rotate={angle}:ow=rotw({angle}):oh=roth({angle}):c=black,{picture}"
    return run_tool("ffmpeg", [
        "-v", "error", "-nostdin", *turn,
        "-ss", f"{jump_milliseconds / 1000:.3f}", *input_options(path), "-i", input_argument(path), *forward,
        "-map", f"0:{stream_index}", "-frames:v", "1",
        "-vf", picture,
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ], time_limit(path), cancelled)


def grab_frame(path: Video, stream_index: int, position_seconds: float, width: int, height: int,
               odd_rotation_clockwise: float | None = None, cancelled: threading.Event | None = None) -> Frame:
    """Raises ToolError when ffmpeg gives no complete frame at that position, Cancelled when `cancelled` is set while ffmpeg runs.

    ffmpeg first jumps straight to the position. In some files (an MPEG-TS file with few keyframes) that jump lands just after a
    keyframe, where no frame can be decoded, and ffmpeg gives nothing. Then it jumps to an earlier point (10 s before, then 20, 40 and
    80 s, never before the start of the file) and decodes forward to the position, which starts at a keyframe once it is early enough."""
    if width < 1 or height < 1:
        raise ValueError(_('a frame must be at least 1 x 1 pixels, not {width} x {height}').format(width=width, height=height))
    expected = width * height * 3
    position = _milliseconds(position_seconds)  # rounded down: rounded up, the last position could pass the last frame
    output = _run_grab(path, stream_index, position, 0, width, height, odd_rotation_clockwise, cancelled)
    step_back = FIRST_STEP_BACK_SECONDS
    jump = position
    while len(output) != expected and jump > 0 and step_back <= LAST_STEP_BACK_SECONDS:
        jump = _milliseconds(position / 1000 - step_back)
        output = _run_grab(path, stream_index, jump, position - jump, width, height, odd_rotation_clockwise, cancelled)
        step_back *= 2
    if len(output) != expected:
        raise ToolError(_('ffmpeg gave no frame at {position_seconds:.1f} seconds').format(position_seconds=position_seconds))
    return Frame(position_seconds, width, height, output)
