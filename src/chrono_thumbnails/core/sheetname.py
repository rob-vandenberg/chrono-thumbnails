"""Where and under which name a sheet is saved (decision D-026): the folder from the Output folder choices, the folder of the run and
of the job, and the name from the File naming scheme. Pure: it touches no file; engine/sheetfiles.py makes the folders, finds a free
name and saves. Every name it makes is checked against the rules of the system, so a name the system does not allow fails only
that video, with a message (OR-4)."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

from chrono_thumbnails.core.headertext import clock
from chrono_thumbnails.core.webaddress import Video

# --- Version ------------------------------------------------------------
__version__ = "sheetname.py 0.0.63"

# --- Version history ----------------------------------------------------
# v0.0.63: The mark of a web address with a query string follows the video's name, with or without its extension (D-027)
# v0.0.61: The place of a video by web address, the names of the frame files and of the combined picture (D-027)
# v0.0.60: Initial: the output folder, One Level Up, One Level Up Folder, a folder per job and per run, the naming scheme, the
#          own suffix, the parts of Multi-Files and the numbers of Incremental filenames and Prevent collisions (D-026)


class SheetNameError(ValueError):
    """The place or name of a sheet cannot be made from the settings; the message says why, for the person."""


class Naming(Enum):
    DEFAULT = "default"  # the video's name
    FOLDER_NAME = "folder_name"  # the name of the video's folder
    FOLDER_AND_FILE = "folder_and_file"  # the folder's name, " - ", the video's name


WINDOWS_FORBIDDEN: str = '<>:"/\\|?*'
WINDOWS_RESERVED: frozenset[str] = frozenset({"CON", "PRN", "AUX", "NUL", *(f"COM{digit}" for digit in range(1, 10)),
                                              *(f"LPT{digit}" for digit in range(1, 10))})
FOLDER_AND_FILE_SEPARATOR: str = " - "
PART_SEPARATOR: str = " - "  # "clip.mp4 - 2.jpg", the second sheet of Multi-Files (D-026 item 6)
FRAME_MARK: str = " - frame "  # "clip.mp4 - frame 03.jpg", the third frame of the sheet clip.mp4.jpg (D-027)
COMBINED_NAME: str = "Combined"  # "Combined 2026-11-13 14-05-09.jpg", the combined picture of a run (D-027)


def name_problem(name: str, windows: bool) -> str | None:
    """Why `name` cannot be one file or folder name on this system, or None when it can. On Windows also its forbidden characters,
    a dot or space at the end, and the reserved device names such as CON."""
    if not name.strip():
        return "is empty"
    if name in (".", ".."):
        return "is no name"
    if "/" in name or "\0" in name:
        return "holds a slash"
    if windows:
        if any(character in WINDOWS_FORBIDDEN or ord(character) < 32 for character in name):
            return f"holds a character Windows does not allow ({WINDOWS_FORBIDDEN})"
        if name[-1] in ". ":
            return "ends with a dot or a space, which Windows does not allow"
        if name.split(".")[0].rstrip(" ").upper() in WINDOWS_RESERVED:
            return "is a name Windows keeps for a device"
    return None


def _checked(name: str, what: str, windows: bool) -> str:
    problem = name_problem(name, windows)
    if problem is not None:
        raise SheetNameError(f"{what} \"{name}\" {problem}")
    return name


@dataclass(frozen=True)
class NamingRules:
    """The fields of the Settings and Environment windows that place and name a sheet (D-026)."""

    own_folder: str | None = None  # Output folder with Your folder; None when Output folder is off
    one_level_up: bool = False
    one_level_up_folder: str | None = None  # One Level Up Folder with its Folder name; None when it is off
    folder_per_run: bool = False
    folder_per_job: bool = False
    naming: Naming = Naming.DEFAULT
    remove_extension: bool = False
    suffix: str = ""  # Add custom suffix to filenames; "" when it is off
    numbered: bool = False  # Incremental filenames
    prevent_collisions: bool = False
    extension: str = "jpg"
    windows: bool = False  # the system's rules for names are those of Windows


def run_folder_name(started: datetime) -> str:
    """The folder of one run: the date and time it started, a name every system allows."""
    return started.strftime("%Y-%m-%d %H-%M-%S")


def sheet_folder(video: Path, rules: NamingRules, run_started: datetime, tag: str = "") -> Path:
    """The folder of the sheet: the first that is on of Output folder, One Level Up Folder and One Level Up, else the video's own
    folder; inside it the run's folder, inside that the job's folder named after the video and `tag`, the mark of a web address
    with a query string (D-026 items 1 to 3, D-027)."""
    if rules.own_folder is not None:
        if not rules.own_folder.strip():
            raise SheetNameError("Output folder is on, but no folder is chosen in Your folder (Environment)")
        folder = Path(rules.own_folder)
        if not folder.is_absolute():
            raise SheetNameError(f"Your folder \"{rules.own_folder}\" is no full path")
    elif rules.one_level_up_folder is not None or rules.one_level_up:
        up = video.parent.parent
        if up == video.parent:
            raise SheetNameError(f"{video.parent} has no folder one level up")
        folder = up
        if rules.one_level_up_folder is not None:
            folder = up / _checked(rules.one_level_up_folder, "One Level Up Folder: the Folder name", rules.windows)
    else:
        folder = video.parent
    if rules.folder_per_run:
        folder = folder / run_folder_name(run_started)
    if rules.folder_per_job:
        folder = folder / _checked(video.stem + tag, "the job's folder", rules.windows)
    return folder


def sheet_base(video: Path, rules: NamingRules, tag: str = "") -> str:
    """The name of the sheet without part, number and extension: the naming scheme, the video's extension kept or removed, `tag`
    (the mark of a web address with a query string, D-027) and the own suffix (D-026 item 4). A video in a folder without a name
    (the top of a drive) is named as by Default."""
    file_part = (video.stem if rules.remove_extension else video.name) + tag
    folder_part = video.parent.name
    if rules.naming is Naming.FOLDER_NAME and folder_part:
        base = folder_part
    elif rules.naming is Naming.FOLDER_AND_FILE and folder_part:
        base = folder_part + FOLDER_AND_FILE_SEPARATOR + file_part
    else:
        base = file_part
    return base + rules.suffix


def part_text(part: int, parts: int) -> str:
    """The mark of a part of Multi-Files in the name, its number with as many digits as the last, so the parts sort; "" for the main
    sheet (part 0)."""
    return "" if part == 0 else f"{PART_SEPARATOR}{part:0{len(str(parts))}d}"


def numbered(base: str, number: int | None) -> str:
    """The name with the number of Incremental filenames or Prevent collisions: "clip.mp4 (2)"; the name itself for None."""
    return base if number is None else f"{base} ({number})"


def first_number(rules: NamingRules) -> int | None:
    """The number a sheet gets when its name is still free: 1 with Incremental filenames, none otherwise (D-026 item 5)."""
    return 1 if rules.numbered else None


def next_number(number: int | None) -> int:
    """The number to try when a name is taken: 2 after the name without a number."""
    return 2 if number is None else number + 1


def sheet_file_name(base: str, number: int | None, rules: NamingRules) -> str:
    """The full name of the sheet, checked against the rules of the system."""
    return _checked(f"{numbered(base, number)}.{rules.extension}", "the sheet's name", rules.windows)


def stand_in_path(video: Video, rules: NamingRules, web_folder: str) -> Path:
    """The path the place and name of a sheet are worked out from: the video file itself; for a web address, a file named after
    the address's last part in Your folder when Output folder is on, else in `web_folder`, the folder chosen last for adding files
    (D-027). Raises SheetNameError when neither is set."""
    if isinstance(video, Path):
        return video
    if rules.own_folder is not None:
        return Path(rules.own_folder) / video.name  # sheet_folder checks Your folder itself
    if not web_folder.strip():
        raise SheetNameError("a video by web address is saved in Your folder (Output folder, Settings) or in the folder chosen last "
                             "for adding files, and neither is set")
    return Path(web_folder) / video.name


def frame_base(sheet: str, number: int, count: int, seconds: float | None) -> str:
    """The name of a frame file without number and extension: the sheet's name, the frame's number in time order with as many
    digits as the last, and with Add time to filename its time, with "-" for ":" (clip.mp4 - frame 03 - 00-01-05) (D-027)."""
    base = f"{sheet}{FRAME_MARK}{number:0{len(str(count))}d}"
    return base if seconds is None else f"{base} - {clock(seconds).replace(':', '-')}"


def combined_base(started: datetime, part: int, parts: int) -> str:
    """The name of the combined picture of a run without number and extension: "Combined" and the run's start; with several packs
    each its number (D-027)."""
    return f"{COMBINED_NAME} {run_folder_name(started)}{part_text(part, parts)}"
