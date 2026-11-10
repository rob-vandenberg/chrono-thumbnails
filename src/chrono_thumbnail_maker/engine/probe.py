"""Reads the properties of one video file with ffprobe."""
from pathlib import Path

from chrono_thumbnail_maker.core.videoinfo import VideoInfo, parse_ffprobe_json
from chrono_thumbnail_maker.engine.tools import input_argument, run_tool

# --- Version ------------------------------------------------------------
__version__ = "probe.py 0.0.1"

# --- Version history ----------------------------------------------------
# v0.0.1: Initial


def probe_video(path: Path) -> VideoInfo:
    """Raises ToolError when ffprobe cannot read the file, VideoInfoError when what it reads is not a usable video."""
    output = run_tool("ffprobe", ["-v", "error", "-print_format", "json", "-show_format", "-show_streams", input_argument(path)])
    return parse_ffprobe_json(output.decode("utf-8", "replace"))
