"""The video files to work on: chosen files, and the video files in chosen folders, with or without their subfolders.

A video file is recognised by its extension; whether it really is a video is found out when it is read. A folder that cannot be read
is reported and skipped; the rest of the list is still made.
"""
import os
from dataclasses import dataclass
from pathlib import Path

from chrono_thumbnails.core.videonames import KNOWN_EXTENSIONS, extension_of
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "filelist.py 2.0.121"

# --- Version history ----------------------------------------------------
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.68: The extensions come from the Video Extensions window instead of a fixed list (D-017)
# v0.0.2: A file given in two spellings or through a link is listed once
# v0.0.1: Initial



@dataclass(frozen=True)
class FileList:
    videos: list[Path]  # each file once, also when given in two spellings or through a link; sorted by its full path
    problems: list[str]  # a line per folder or file that could not be used, for the person


def is_video_name(path: Path, extensions: frozenset[str] | None = None) -> bool:
    """Whether the name counts as a video: its extension is one of those ticked in the Video Extensions window (D-017)."""
    return extension_of(path.name) in (extensions if extensions is not None else frozenset(KNOWN_EXTENSIONS))


def collect_videos(files: list[Path], folders: list[Path], include_subfolders: bool,
                   extensions: frozenset[str] | None = None) -> FileList:
    found: set[Path] = set()
    problems: list[str] = []
    for file in files:
        if file.is_file():
            found.add(file.resolve())
        else:
            problems.append(_('{file}: not found').format(file=file))
    for folder in folders:
        if not folder.is_dir():
            problems.append(_('{folder}: not a folder').format(folder=folder))
            continue
        for current, subfolders, names in os.walk(folder, onerror=lambda error: problems.append(_('{filename}: cannot be read').format(filename=error.filename))):
            if not include_subfolders:
                subfolders.clear()
            else:
                subfolders.sort()
            for name in names:
                path = Path(current, name)
                if is_video_name(path, extensions) and path.is_file():
                    found.add(path.resolve())
    return FileList(sorted(found), problems)
