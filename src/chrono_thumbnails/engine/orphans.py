"""Delete orphan Screenlists in the Output Folder (decision D-026 item 10): before a run, every picture in Your folder whose
video has gone is taken away. A picture that holds no video is never touched, and one whose video's folder cannot be reached or
is empty is kept, so sheets are never lost because a share or a disk is not mounted at that moment."""
import os
import threading
from pathlib import Path

from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.webaddress import web_address
from chrono_thumbnails.engine.jobs import wait_while_held
from chrono_thumbnails.engine.sheetfiles import SourceReader
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "orphans.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: orphan_folder moved here from the main window; SourceReader comes from sheetfiles (D-034)
# v3.0.131: A folder that cannot be read is named under the list, never skipped in silence (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.70: BMP and TIFF count as pictures of ours too (D-017)
# v0.0.69: A cancel stops the walk and the deleting at once (D-026 item 10)
# v0.0.68: Initial: the pictures in Your folder whose video has gone (D-026 item 10)

PICTURE_SUFFIXES: frozenset[str] = frozenset({".jpg", ".jpeg", ".bmp", ".png", ".tiff", ".tif"})  # the formats the program writes


def orphan_folder(program: ProgramSettings) -> Path | None:
    """The folder the orphan clean-up goes through: Your folder, when Delete orphan Screenlists and Output folder are both on
    and a folder is chosen; None when there is nothing to do (D-026 item 10)."""
    if not (program.flag("delete_orphans") and program.flag("own_folder_on")):
        return None
    folder = program.text("own_folder").strip()
    return Path(folder) if folder else None


def is_orphan(picture: Path, source: str) -> bool:
    """Whether the picture is an orphan: it holds a video that is gone while its folder is there. A picture without a video, one
    of a web address, and one whose folder cannot be reached are no orphans (D-026 item 10)."""
    if not source or web_address(source) is not None:
        return False
    video = Path(source)
    folder = video.parent
    try:
        if not folder.is_dir():  # the share or disk is not mounted: nothing is said about the video
            return False
        if not any(folder.iterdir()):  # an empty folder is a share or disk that is not mounted, or holds nothing to go by
            return False
        return not video.exists()
    except OSError:  # a folder that cannot be reached says nothing either
        return False


def orphan_pictures(folder: Path, read_source: SourceReader, cancelled: threading.Event | None = None,
                    problems: list[str] | None = None) -> list[Path]:
    """Every picture in `folder` and its subfolders whose video has gone, in order. A folder that cannot be read is skipped with a
    line in `problems` for the person, so a skipped folder never looks checked (OR-4, D-034); a cancel stops the walk at once."""
    found: list[Path] = []

    def unreadable(error: OSError) -> None:
        if problems is not None:
            problems.append(_('{path}: could not be read ({value})').format(path=error.filename, value=error.strerror or error))

    for current, _subfolders, names in os.walk(folder, onerror=unreadable):
        wait_while_held(cancelled)  # Stop holds the scan between folders (D-018 item 15)
        if cancelled is not None and cancelled.is_set():
            return found
        for name in sorted(names):
            wait_while_held(cancelled)  # and between pictures, so the hold bites at once
            if cancelled is not None and cancelled.is_set():
                return found
            path = Path(current, name)
            if path.suffix.lower() not in PICTURE_SUFFIXES:
                continue
            try:
                if is_orphan(path, read_source(path)):
                    found.append(path)
            except OSError:
                continue
    return found


def delete_orphans(folder: Path, read_source: SourceReader, cancelled: threading.Event | None = None) -> tuple[list[Path], list[str]]:
    """Deletes the orphan pictures of `folder`; gives the ones that went and a line per folder that could not be read and per
    picture that could not be deleted, for the person (OR-4: a picture that cannot be deleted never stops the run). A cancel stops it at once."""
    deleted: list[Path] = []
    problems: list[str] = []
    for path in orphan_pictures(folder, read_source, cancelled, problems):
        wait_while_held(cancelled)
        if cancelled is not None and cancelled.is_set():
            break
        try:
            path.unlink()
            deleted.append(path)
        except OSError as error:
            problems.append(_('{path}: could not be deleted ({value})').format(path=path, value=error.strerror or error))
    return deleted, problems
