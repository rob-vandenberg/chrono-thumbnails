"""Reads the properties of one video file with ffprobe."""
from chrono_thumbnails.core.videoinfo import VideoInfo, parse_ffprobe_json
from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.engine.tools import input_argument, run_tool

# --- Version ------------------------------------------------------------
__version__ = "probe.py 0.0.61"

# --- Version history ----------------------------------------------------
# v0.0.61: A video by web address is read too (D-027)
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial


def probe_video(path: Video) -> VideoInfo:
    """Raises ToolError when ffprobe cannot read the file or address, VideoInfoError when what it reads is not a usable video."""
    output = run_tool("ffprobe", ["-v", "error", "-print_format", "json", "-show_format", "-show_streams", input_argument(path)])
    return parse_ffprobe_json(output.decode("utf-8", "replace"))
