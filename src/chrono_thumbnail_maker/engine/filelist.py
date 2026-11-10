"""The video files to work on: chosen files, and the video files in chosen folders, with or without their subfolders.

A video file is recognised by its extension; whether it really is a video is found out when it is read. A folder that cannot be read
is reported and skipped; the rest of the list is still made.
"""
import os
from dataclasses import dataclass
from pathlib import Path

# --- Version ------------------------------------------------------------
__version__ = "filelist.py 0.0.2"

# --- Version history ----------------------------------------------------
# v0.0.2: A file given in two spellings or through a link is listed once
# v0.0.1: Initial

VIDEO_SUFFIXES: frozenset[str] = frozenset({
    ".3g2", ".3gp", ".asf", ".avi", ".divx", ".dv", ".f4v", ".flv", ".m2t", ".m2ts", ".m2v", ".m4v", ".mkv", ".mod", ".mov", ".mp4",
    ".mpe", ".mpeg", ".mpg", ".mts", ".mxf", ".ogm", ".ogv", ".qt", ".rm", ".rmvb", ".tod", ".ts", ".vob", ".webm", ".wmv", ".wtv",
})


@dataclass(frozen=True)
class FileList:
    videos: list[Path]  # each file once, also when given in two spellings or through a link; sorted by its full path
    problems: list[str]  # a line per folder or file that could not be used, for the person


def is_video_name(path: Path) -> bool:
    return path.suffix.lower() in VIDEO_SUFFIXES


def collect_videos(files: list[Path], folders: list[Path], include_subfolders: bool) -> FileList:
    found: set[Path] = set()
    problems: list[str] = []
    for file in files:
        if file.is_file():
            found.add(file.resolve())
        else:
            problems.append(f"{file}: not found")
    for folder in folders:
        if not folder.is_dir():
            problems.append(f"{folder}: not a folder")
            continue
        for current, subfolders, names in os.walk(folder, onerror=lambda error: problems.append(f"{error.filename}: cannot be read")):
            if not include_subfolders:
                subfolders.clear()
            else:
                subfolders.sort()
            for name in names:
                path = Path(current, name)
                if is_video_name(path) and path.is_file():
                    found.add(path.resolve())
    return FileList(sorted(found), problems)
