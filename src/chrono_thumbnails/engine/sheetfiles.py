"""The files of the sheets of one video (decision D-026): the naming rules from the Settings and Environment windows, the folder made
when it is missing, a free name taken so no other sheet is overwritten, the check for Skip, and the video's date and time on the
sheet. Every failure is an OSError or a SheetNameError with a message for the person, for that video only (OR-4)."""
import os
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from chrono_thumbnails.config.profile import FieldValues
from chrono_thumbnails.core.sheetname import (Naming, NamingRules, first_number, next_number, part_text, sheet_base, sheet_file_name,
                                              sheet_folder)
from chrono_thumbnails.core.webaddress import Video

# --- Version ------------------------------------------------------------
__version__ = "sheetfiles.py 0.0.63"

# --- Version history ----------------------------------------------------
# v0.0.63: The place takes the mark of a web address with a query string (D-027); a date that cannot be set says the sheets were
#          not kept (D-026 item 9)
# v0.0.62: Skip counts a sheet only when it holds this video as its source, at its first name or a later number of it; the folder
#          is checked for writing before the first frame (D-026 items 7 and 8)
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


def sheet_place(video: Path, rules: NamingRules, run_started: datetime, parts: tuple[int, ...] = (0,), tag: str = "") -> SheetPlace:
    """The folder and names of the sheets: part 0 is the main sheet, 1 and up the parts of Multi-Files; `tag` is the mark of a web
    address with a query string (D-027). Raises SheetNameError."""
    base = sheet_base(video, rules, tag)
    count = max(parts)
    place = SheetPlace(sheet_folder(video, rules, run_started, tag), tuple(base + part_text(part, count) for part in parts))
    for name in place.bases:
        sheet_file_name(name, first_number(rules), rules)  # a name the system does not allow fails before any frame is taken
    return place


def video_source(video: Video) -> str:
    """The text a saved sheet keeps of the video it was made from: the video's full path, or its web address (D-026 item 8)."""
    return os.path.abspath(video) if isinstance(video, Path) else str(video)


type SourceReader = Callable[[Path], str]  # the source a saved picture holds; "" when it holds none or cannot be read


def existing_sheet(folder: Path, base: str, rules: NamingRules, source: str, read_source: SourceReader) -> Path | None:
    """The sheet of this video under one of the names it would get: its first name and, with Prevent collisions or Incremental
    filenames, the numbered names in order until the first missing one. A sheet counts only when it holds this video as its source;
    one without a source (made before 0.0.62) counts by its name, at the first name only. None when there is none (D-026 item 8)."""
    first = first_number(rules)
    number = first
    while True:
        path = folder / sheet_file_name(base, number, rules)
        if not path.exists():
            return None
        held = read_source(path)
        if held == source or (not held and number == first):
            return path
        if not rules.numbered and not rules.prevent_collisions:
            return None
        number = next_number(number)


def existing_sheets(place: SheetPlace, rules: NamingRules, source: str, read_source: SourceReader) -> list[Path] | None:
    """Skip the video file if ALL output files already EXIST: the existing file of every name of the place, in order; None when one
    is missing (D-026 item 8)."""
    found: list[Path] = []
    for base in place.bases:
        path = existing_sheet(place.folder, base, rules, source, read_source)
        if path is None:
            return None
        found.append(path)
    return found


def make_folder(folder: Path) -> None:
    """The folder with every folder above it that is missing. Raises OSError with a message."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise OSError(f"the folder {folder} could not be made ({error.strerror or error})") from error


def check_writable(folder: Path) -> None:
    """A small temporary file is made in the folder and removed again, so a folder that cannot be written fails the video before the
    first frame is taken (D-026 item 7). Raises OSError with the message of a sheet that cannot be saved."""
    try:
        handle, name = tempfile.mkstemp(prefix=".chrono-thumbnails-", suffix=".check", dir=folder)
        os.close(handle)
        os.remove(name)
    except OSError as error:
        raise OSError(f"the sheet could not be saved in {folder} ({error.strerror or error})") from error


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
        raise OSError(f"the video's date and time could not be set on {sheet} ({error.strerror or error})") from error
