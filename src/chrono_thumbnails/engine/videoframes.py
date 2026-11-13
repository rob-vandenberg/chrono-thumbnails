"""All frames of one video for its sheet: read the properties, work out the positions, take the frames one after another."""
import threading
from dataclasses import dataclass
from pathlib import Path

from chrono_thumbnails.core.positions import Cut, frame_positions
from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.engine.grab import Frame, grab_frame
from chrono_thumbnails.engine.jobs import Cancelled
from chrono_thumbnails.engine.probe import probe_video

# --- Version ------------------------------------------------------------
__version__ = "videoframes.py 0.0.49"

# --- Version history ----------------------------------------------------
# v0.0.49: A turn that is no quarter turn reaches the frame grab (D-005)
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial


@dataclass(frozen=True)
class VideoFrames:
    path: Path
    info: VideoInfo
    frames: list[Frame]


def thumbnail_height(info: VideoInfo, width: int) -> int:
    """The height that keeps the upright shape of the video at this width."""
    return max(1, round(width * info.display_height / info.display_width))


def grab_video_frames(path: Path, count: int, cut_start: Cut, cut_end: Cut, width: int, cancelled: threading.Event) -> VideoFrames:
    """Raises ToolError or VideoInfoError when the video cannot be read, Cancelled when the run was cancelled between two frames."""
    info = probe_video(path)
    height = thumbnail_height(info, width)
    frames: list[Frame] = []
    for position in frame_positions(info.duration_seconds, info.frame_seconds, count, cut_start, cut_end):
        if cancelled.is_set():
            raise Cancelled
        frames.append(grab_frame(path, info.stream_index, position, width, height, info.odd_rotation_clockwise))
    return VideoFrames(path, info, frames)
