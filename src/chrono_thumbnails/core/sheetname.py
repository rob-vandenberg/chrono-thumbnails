"""Where and under which name a sheet is saved (decision D-026): the folder from the Output folder choices, the folder of the run and
of the job, and the name from the File naming scheme. Pure: it touches no file; engine/sheetfiles.py makes the folders, finds a free
name and saves. Every name it makes is checked against the rules of the system, so a name the system does not allow fails only
that video, with a message (OR-4)."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

# --- Version ------------------------------------------------------------
__version__ = "sheetname.py 0.0.60"

# --- Version history ----------------------------------------------------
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


def sheet_folder(video: Path, rules: NamingRules, run_started: datetime) -> Path:
    """The folder of the sheet: the first that is on of Output folder, One Level Up Folder and One Level Up, else the video's own
    folder; inside it the run's folder, inside that the job's folder named after the video (D-026 items 1 to 3)."""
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
        folder = folder / _checked(video.stem, "the job's folder", rules.windows)
    return folder


def sheet_base(video: Path, rules: NamingRules) -> str:
    """The name of the sheet without part, number and extension: the naming scheme, the video's extension kept or removed, and the
    own suffix (D-026 item 4). A video in a folder without a name (the top of a drive) is named as by Default."""
    file_part = video.stem if rules.remove_extension else video.name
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
