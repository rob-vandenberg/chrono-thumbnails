"""The files of the sheets of one video (decision D-026): the naming rules from the Settings and Environment windows, the folder made
when it is missing, a free name taken so no other sheet is overwritten, the check for Skip, and the video's date and time on the
sheet. Every failure is an OSError or a SheetNameError with a message for the person, for that video only (OR-4)."""
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from chrono_thumbnails.config.profile import FieldValues
from chrono_thumbnails.core.sheetname import (Naming, NamingRules, first_number, next_number, part_text, sheet_base, sheet_file_name,
                                              sheet_folder)

# --- Version ------------------------------------------------------------
__version__ = "sheetfiles.py 0.0.60"

# --- Version history ----------------------------------------------------
# v0.0.60: Initial: the naming rules, the folder, a free name, Skip, the video's date and time on the sheet (D-026)


def naming_rules(program: FieldValues, platform: str = sys.platform) -> NamingRules:
    """The fields of the Settings and Environment windows that place and name a sheet."""
    return NamingRules(
        own_folder=program.text("own_folder") if program.flag("own_folder_on") else None,
        one_level_up=program.flag("one_level_up"),
        one_level_up_folder=program.text("named_folder") if program.flag("one_level_up_folder_on") else None,
        folder_per_run=program.flag("folder_per_run"),
        folder_per_job=program.flag("folder_per_job"),
        naming=Naming(program.text("naming")),
        remove_extension=program.flag("remove_video_extension"),
        suffix=program.text("custom_suffix") if program.flag("custom_suffix_on") else "",
        numbered=program.flag("numbered_names"),
        prevent_collisions=program.flag("prevent_collisions"),
        extension=program.text("output_format"),
        windows=platform == "win32",
    )


@dataclass(frozen=True)
class SheetPlace:
    """Where the sheets of one video go: the folder and the name of each sheet without number and extension."""

    folder: Path
    bases: tuple[str, ...]  # the main sheet or the parts of Multi-Files, in order


def sheet_place(video: Path, rules: NamingRules, run_started: datetime, parts: tuple[int, ...] = (0,)) -> SheetPlace:
    """The folder and names of the sheets: part 0 is the main sheet, 1 and up the parts of Multi-Files. Raises SheetNameError."""
    base = sheet_base(video, rules)
    count = max(parts)
    place = SheetPlace(sheet_folder(video, rules, run_started), tuple(base + part_text(part, count) for part in parts))
    for name in place.bases:
        sheet_file_name(name, first_number(rules), rules)  # a name the system does not allow fails before any frame is taken
    return place


def all_exist(place: SheetPlace, rules: NamingRules) -> bool:
    """Skip the video file if ALL output files already EXIST: each sheet's first name, the one it gets in an empty folder."""
    return all((place.folder / sheet_file_name(base, first_number(rules), rules)).exists() for base in place.bases)


def make_folder(folder: Path) -> None:
    """The folder with every folder above it that is missing. Raises OSError with a message."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise OSError(f"the folder {folder} could not be made ({error.strerror or error})") from error


def take_name(folder: Path, base: str, rules: NamingRules) -> tuple[Path, bool]:
    """The file the sheet is written to, and whether it was made here empty to hold the name. Without Incremental filenames and
    Prevent collisions it is the name itself, and a sheet there is overwritten; with either, the first free name of the numbers is
    made at once, so two videos at the same time never get the same name (D-026 item 5). Raises OSError."""
    number = first_number(rules)
    if not rules.numbered and not rules.prevent_collisions:
        return folder / sheet_file_name(base, number, rules), False
    while True:
        path = folder / sheet_file_name(base, number, rules)
        try:
            with open(path, "x"):
                pass
        except FileExistsError:
            number = next_number(number)
            continue
        except OSError as error:
            if path.exists():  # Windows says "permission denied", not "exists", for a folder of that name: taken too
                number = next_number(number)
                continue
            raise OSError(f"the sheet could not be saved in {folder} ({error.strerror or error})") from error
        return path, True


def copy_date(video: Path, sheet: Path) -> None:
    """Save files with the original Date/Time: the sheet gets the video's date and time of the last change, on Linux and Windows.
    Raises OSError with a message."""
    try:
        times = os.stat(video)
        os.utime(sheet, ns=(times.st_atime_ns, times.st_mtime_ns))
    except OSError as error:
        raise OSError(f"the sheet {sheet} was saved, but the video's date and time could not be set on it ({error.strerror or error})") from error
