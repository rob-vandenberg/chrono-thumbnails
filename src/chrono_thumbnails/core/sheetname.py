"""Where and under which name a sheet is saved (decision D-026): the folder from the Output folder choices, the folder of the run and
of the job, and the name from the File naming scheme. Pure: it touches no file; engine/sheetfiles.py makes the folders, finds a free
name and saves. Every name it makes is checked against the rules of the system, so a name the system does not allow fails only
that video, with a message (OR-4)."""
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from chrono_thumbnails.core.headertext import clock
from chrono_thumbnails.core.webaddress import UNSAFE_IN_NAMES, Video
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "sheetname.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: combined_name: the name of the combined picture, beside COMBINED_FALLBACK (D-034)
# v2.0.123: Its messages name the labels the Settings window shows today
# v2.0.121: Every message in the chosen language, each a whole sentence (D-033)
# v0.0.71: What source_kept means with Prevent collisions on and off, said in full (D-026 item 5)
# v0.0.68: One Level Up and One Level Up Folder are gone; Preserve folders structure makes the video\'s own folders again
#          inside Your folder (D-026 item 1)
# v0.0.65: The names of the reference program: "_(COPY_0001)" for a taken name, "_multi.0001" for a part, ".0000" for a frame file,
#          "_<folder>.all" for the combined picture, "Run_000001" for the folder of a run, "<folder>_0001" and "<folder>_<file>"
#          for the naming schemes; the folder of a job is named after the sheet (D-026, D-027)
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


WINDOWS_FORBIDDEN: str = UNSAFE_IN_NAMES  # one list for a sheet's name and a profile's name
FIRST_PRINTABLE = 32  # the characters below this one are control characters, which Windows refuses in a name
WINDOWS_RESERVED: frozenset[str] = frozenset({"CON", "PRN", "AUX", "NUL", *(f"COM{digit}" for digit in range(1, 10)),
                                              *(f"LPT{digit}" for digit in range(1, 10))})
FOLDER_AND_FILE_SEPARATOR: str = "_"  # "Holiday_clip.mp4.jpg", the naming scheme Folder name + File name (D-026 item 4)
SCHEME_DIGITS: int = 4  # "Holiday_0001.jpg", the naming scheme Based on the Folder name: a number per sheet in the folder
COPY_MARK: str = "_(COPY_"  # "clip.mp4_(COPY_0001).jpg", the name a sheet gets when its own name is taken (D-026 item 5)
COPY_DIGITS: int = 4
LAST_COPY: int = 9999  # the highest number tried: the reference program stops there too
MULTI_MARK: str = "_multi."  # "clip.mp4_multi.0001.jpg", the first part of Multi-Files (D-026 item 6)
MULTI_DIGITS: int = 4
FRAME_DIGITS: int = 4  # "clip.mp4.0000.jpg", the first frame file of the sheet clip.mp4.jpg (D-027)
COMBINED_MARK: str = ".all"  # "_Holiday.all.jpg", the combined picture of the sheets of a run (D-027)
COMBINED_FALLBACK: str = "all"  # the name used for the combined picture when the first video sits in a folder without a name
PACK_MARK: str = "_pack."  # "_Holiday.all_pack.0001.jpg", the first pack of the combined pictures (D-027)
PACK_DIGITS: int = 4
RUN_FOLDER: str = "Run_"  # "Run_000001", the folder of one run (D-026 item 3)
RUN_DIGITS: int = 6
LAST_RUN: int = 999999
JOB_FOLDER_MARK: str = "_folder"  # "clip.mp4_folder", the folder of a job when "clip.mp4" and "clip" are files already


def combined_name(first: Video, sheets: list[Path]) -> str:
    """The name the combined picture is named after: the folder the first video of the run is in, else the folder of the first
    sheet, else COMBINED_FALLBACK (D-027)."""
    folder_name = Path(first).parent.name if isinstance(first, Path) else ""
    return folder_name or sheets[0].parent.name or COMBINED_FALLBACK


def name_problem(name: str, windows: bool) -> str | None:
    """Why `name` cannot be one file or folder name on this system, as a whole sentence with the fields {what} and {name}, or None
    when it can. On Windows also its forbidden characters,
    a dot or space at the end, and the reserved device names such as CON."""
    if not name.strip():
        return _('{what} "{name}" is empty')
    if name in (".", ".."):
        return _('{what} "{name}" is no name')
    if "/" in name or "\0" in name:
        return _('{what} "{name}" holds a slash')
    if windows:
        if any(character in WINDOWS_FORBIDDEN or ord(character) < FIRST_PRINTABLE for character in name):
            return _('{what} "{name}" holds a character Windows does not allow ({characters})').format(what="{what}", name="{name}", characters=WINDOWS_FORBIDDEN)
        if name[-1] in ". ":
            return _('{what} "{name}" ends with a dot or a space, which Windows does not allow')
        if name.split(".")[0].rstrip(" ").upper() in WINDOWS_RESERVED:
            return _('{what} "{name}" is a name Windows keeps for a device')
    return None


def _checked(name: str, what: str, windows: bool) -> str:
    problem = name_problem(name, windows)
    if problem is not None:
        raise SheetNameError(problem.format(what=what, name=name))
    return name


@dataclass(frozen=True)
class NamingRules:
    """The fields of the Settings and Environment windows that place and name a sheet (D-026)."""

    own_folder: str | None = None  # Output folder with Your folder; None when Output folder is off
    preserve_folders: bool = False  # Preserve folders structure: the video's own folders again inside Your folder
    folder_per_run: bool = False
    folder_per_job: bool = False
    naming: Naming = Naming.DEFAULT
    remove_extension: bool = False
    suffix: str = ""  # Add custom suffix to filenames; "" when it is off
    numbered: bool = False  # Incremental filenames
    prevent_collisions: bool = False
    extension: str = "jpg"
    source_kept: bool = True  # whether the picture format can hold the video it was made from (JPG and PNG can, BMP and TIFF
    #                           cannot); without it Prevent collisions goes by the name alone and
    #                           writes over no picture at all, while with the option off the picture is written over (D-026 item 5)
    windows: bool = False  # the system's rules for names are those of Windows


def run_folder_name(number: int) -> str:
    """The folder of one run: "Run_000001", counting up in the folder it is made in (D-026 item 3)."""
    return f"{RUN_FOLDER}{number:0{RUN_DIGITS}d}"


def job_folder_names(base: str) -> tuple[str, str, str]:
    """The names tried for the folder of one job, in order: the sheet's own name ("clip.mp4"), that name without its last
    extension ("clip"), and that name with "_folder" ("clip.mp4_folder"). engine/sheetfiles.py takes the first that is not a file
    already, as the reference program does (D-026 item 2)."""
    return base, Path(base).stem or base, base + JOB_FOLDER_MARK


def _inside(folder: Path, outer: Path) -> bool:
    """Whether `folder` is `outer` or lies in it. A video by web address has Your folder as its folder, so its sheet is not put
    in a rebuild of that folder inside itself (D-026 item 1)."""
    try:
        folder.relative_to(outer)
    except ValueError:
        return False
    return True


def preserved_folders(video: Path, mount: Path) -> Path:
    """Preserve folders structure: the video's own folders below the disk or share it sits on, to be made again inside Your
    folder. On Windows that is the path without its drive ("D:\\Movies\\Holiday" gives "Movies/Holiday"), on Linux the path
    below the mount point, which is the same idea (D-026 item 1)."""
    folder = video.parent
    try:
        return folder.relative_to(mount)
    except ValueError:
        return Path(*folder.parts[1:]) if folder.is_absolute() else folder


def base_folder(video: Path, rules: NamingRules, mount: Path | None = None) -> Path:
    """The folder the sheets of this video go in, before the folder of the run and of the job: Your folder when Output folder is
    on, else the video's own folder. With Preserve folders structure the video's own folders are made again inside Your folder,
    below the disk or share the video sits on, which `mount` names (D-026 item 1)."""
    if rules.own_folder is None:
        return video.parent
    if not rules.own_folder.strip():
        raise SheetNameError(_("Save sheets in this folder is on, but no folder is chosen in The folder for the sheets (Files)"))
    folder = Path(rules.own_folder)
    if not folder.is_absolute():
        raise SheetNameError(_('The folder for the sheets "{own_folder}" is no full path').format(own_folder=rules.own_folder))
    if rules.preserve_folders and not _inside(video.parent, folder):  # a video already in Your folder is not rebuilt there
        inside = preserved_folders(video, mount if mount is not None else Path(video.anchor or "/"))
        for part in inside.parts:
            _checked(part, _("Preserve folders structure: the folder"), rules.windows)
        folder = folder / inside
    return folder


def sheet_folder(base_of_sheets: Path, run_folder: str | None, job_folder: str | None, windows: bool) -> Path:
    """The folder of the sheets: inside `base_of_sheets` the folder of the run and inside that the folder of the job, each when it
    is on; engine/sheetfiles.py works out both names, since they count up and dodge files that exist (D-026 items 2 and 3)."""
    folder = base_of_sheets
    if run_folder is not None:
        folder = folder / _checked(run_folder, _("the run's folder"), windows)
    if job_folder is not None:
        folder = folder / _checked(job_folder, _("the job's folder"), windows)
    return folder


def sheet_base(video: Path, rules: NamingRules, tag: str = "") -> str:
    """The name of the sheet without part, number and extension: the naming scheme, the video's extension kept or removed, `tag`
    (the mark of a web address with a query string, D-027) and the own suffix, put in exactly as typed (D-026 item 4). Based on
    the Folder name gives the folder's name alone; engine/sheetfiles.py adds the number every sheet of that scheme gets. A video
    in a folder without a name (the top of a drive) is named as by Default."""
    file_part = (video.stem if rules.remove_extension else video.name) + tag
    folder_part = video.parent.name
    if rules.naming is Naming.FOLDER_NAME and folder_part:
        base = folder_part
    elif rules.naming is Naming.FOLDER_AND_FILE and folder_part:
        base = folder_part + FOLDER_AND_FILE_SEPARATOR + file_part
    else:
        base = file_part
    return base + rules.suffix


def part_text(part: int, parts: int = 0) -> str:
    """The mark of a part of Multi-Files in the name: "_multi.0001" and up; "" for the main sheet (part 0). `parts` is not used:
    the number always has four digits, as in the reference program (D-026 item 6)."""
    return "" if part == 0 else f"{MULTI_MARK}{part:0{MULTI_DIGITS}d}"


def part_stamp(part: int, parts: int) -> str:
    """The mark a part of Multi-Files carries in its corner: "[001 / 003]"; "" for the main sheet (part 0) (D-026 item 6)."""
    return "" if part == 0 else f"[{part:03d} / {parts:03d}]"


def scheme_numbered(base: str, number: int) -> str:
    """The name of a sheet of the naming scheme Based on the Folder name: "Holiday_0001" (D-026 item 4)."""
    return f"{base}_{number:0{SCHEME_DIGITS}d}"


def numbered(base: str, number: int | None) -> str:
    """The name with the number a taken name gets: "clip.mp4_(COPY_0002)"; the name itself for None (D-026 item 5)."""
    return base if number is None else f"{base}{COPY_MARK}{number:0{COPY_DIGITS}d})"


def first_number(rules: NamingRules) -> int | None:
    """The number a sheet gets while its own name is free: none. Incremental filenames and Prevent collisions both start from the
    name itself and add a number only when that name is taken, as the reference program does (D-026 item 5)."""
    return None


def next_number(number: int | None) -> int:
    """The number to try when a name is taken: 1 after the name without a number."""
    return 1 if number is None else number + 1


def sheet_file_name(base: str, number: int | None, rules: NamingRules) -> str:
    """The full name of the sheet, checked against the rules of the system."""
    return _checked(f"{numbered(base, number)}.{rules.extension}", _("the sheet's name"), rules.windows)


def stand_in_path(video: Video, rules: NamingRules, internet_folder: str) -> Path:
    """The path the place and name of a sheet are worked out from: the video file itself; for a web address, a file named after
    the address's last part in Your folder when Output folder is on, else in `internet_folder`, the "Internet" folder of the
    settings folder, as the reference program does (D-027). Raises SheetNameError when neither is set."""
    if isinstance(video, Path):
        return video
    if rules.own_folder is not None:
        return Path(rules.own_folder) / video.name  # base_folder checks Your folder itself
    if not internet_folder.strip():
        raise SheetNameError(_("a video by web address is saved in The folder for the sheets (Files, Settings) or in the \"Internet\" "
                             "folder of the settings folder, and neither is set"))
    return Path(internet_folder) / video.name


def frame_base(sheet: str, index: int, seconds: float | None = None) -> str:
    """The name of a frame file without number and extension: the sheet's name, a dot and the frame's number in time order from
    0000, and with Add time to filename its time, with "-" for ":" (clip.mp4.0002 - 00-01-05) (D-027)."""
    base = f"{sheet}.{index:0{FRAME_DIGITS}d}"
    return base if seconds is None else f"{base} - {clock(seconds).replace(':', '-')}"


def combined_base(folder_name: str, pack: int = 0) -> str:
    """The name of the combined picture of a run without number and extension: an underscore, the name of the folder the first
    video of the run is in, and ".all"; with several packs each its own "_pack.0001" (D-027)."""
    name = f"_{folder_name}{COMBINED_MARK}"
    return name if pack == 0 else f"{name}{PACK_MARK}{pack:0{PACK_DIGITS}d}"
