"""The files of the sheets of one video (decision D-026): the naming rules from the Settings and Environment windows, the folder made
when it is missing, a free name taken so no other sheet is overwritten, the check for Skip, and the video's date and time on the
sheet. Every failure is an OSError or a SheetNameError with a message for the person, for that video only (OR-4)."""
import os
import sys
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from chrono_thumbnails.config.profile import FieldValues
from chrono_thumbnails.core.sheetname import (LAST_COPY, LAST_RUN, Naming, NamingRules, SheetNameError, base_folder, first_number,
                                              job_folder_names, next_number, part_text, run_folder_name, scheme_numbered,
                                              sheet_base, sheet_file_name, sheet_folder)
from chrono_thumbnails.core.videonames import FORMATS_WITH_SOURCE
from chrono_thumbnails.core.webaddress import Video

# --- Version ------------------------------------------------------------
__version__ = "sheetfiles.py 0.0.70"

# --- Version history ----------------------------------------------------
# v0.0.70: A format that keeps no video in the file (BMP, TIFF): with Prevent collisions the run itself remembers which video
#          wrote which name, so another video of this run never writes over it, while the video does take its own sheet of an
#          earlier run back (D-026 item 5)
# v0.0.68: Preserve folders structure makes the video\'s folders again below its mount point; One Level Up is gone (D-026)
# v0.0.65: The names of the reference program: a taken name is overwritten when the sheet there holds this video, else it gets
#          "_(COPY_0001)"; Incremental filenames numbers only a name that exists and is off while Skip is on; Skip looks only at
#          the names; the run's folder counts up and the job's folder is named after the sheet (D-026)
# v0.0.63: The place takes the mark of a web address with a query string (D-027); a date that cannot be set says the sheets were
#          not kept (D-026 item 9)
# v0.0.62: Skip counts a sheet only when it holds this video as its source, at its first name or a later number of it; the folder
#          is checked for writing before the first frame (D-026 items 7 and 8)
# v0.0.60: Initial: the naming rules, the folder, a free name, Skip, the video's date and time on the sheet (D-026)


def naming_rules(program: FieldValues, platform: str = sys.platform) -> NamingRules:
    """The fields of the Settings and Environment windows that place and name a sheet."""
    return NamingRules(
        own_folder=program.text("own_folder") if program.flag("own_folder_on") else None,
        preserve_folders=program.flag("preserve_folders"),
        folder_per_run=program.flag("folder_per_run"),
        folder_per_job=program.flag("folder_per_job"),
        naming=Naming(program.text("naming")),
        remove_extension=program.flag("remove_video_extension"),
        suffix=program.text("custom_suffix") if program.flag("custom_suffix_on") else "",
        # Incremental filenames works only while Skip existing is off, as in the reference program (D-026 item 5)
        numbered=program.flag("numbered_names") and not program.flag("skip_existing"),
        prevent_collisions=program.flag("prevent_collisions"),
        extension=program.text("output_format"),
        source_kept=program.text("output_format") in FORMATS_WITH_SOURCE,
        windows=platform == "win32",
    )


@dataclass(frozen=True)
class SheetPlace:
    """Where the sheets of one video go: the folder and the name of each sheet without number and extension."""

    folder: Path
    bases: tuple[str, ...]  # the main sheet or the parts of Multi-Files, in order


_run_folders: dict[tuple[str, datetime], str] = {}  # the folder chosen for one run in one base folder, so every video shares it
_run_lock = threading.Lock()


def mount_of(path: Path) -> Path:
    """The disk or share a file sits on: the first folder above it that is a mount point, or the root. It stands for the drive
    letter of Windows in Preserve folders structure (D-026 item 1)."""
    folder = path if path.is_dir() else path.parent
    while True:
        try:
            if os.path.ismount(folder):
                return folder
        except OSError:
            break
        if folder.parent == folder:
            break
        folder = folder.parent
    return Path(path.anchor or "/")


def run_folder_for(parent: Path, started: datetime) -> str:
    """Create a new folder for each run: "Run_000001" and up, the first number not taken in `parent`. Every video of the same run
    that lands in the same folder gets the same name, also while several videos run at the same time (D-026 item 3). Raises
    SheetNameError when every number is taken."""
    key = (str(parent), started)
    with _run_lock:
        known = _run_folders.get(key)
        if known is not None:
            return known
        number = 1
        while number <= LAST_RUN and (parent / run_folder_name(number)).exists():
            number += 1
        if number > LAST_RUN:
            raise SheetNameError(f"{parent} holds a folder of every run number up to {LAST_RUN}")
        name = run_folder_name(number)
        for old in [key_of for key_of in _run_folders if key_of[1] != started]:  # the folders of earlier runs are not needed again
            del _run_folders[old]
        _run_folders[key] = name
        return name


def job_folder_for(folder: Path, base: str) -> str:
    """Save each job in its own folder: the sheet's own name ("clip.mp4"); when a file of that name is there already its name
    without the last extension ("clip"), and when that is a file too "clip.mp4_folder" (D-026 item 2)."""
    names = job_folder_names(base)
    for name in names:
        if not (folder / name).is_file():
            return name
    return names[-1]


def sheet_place(video: Path, rules: NamingRules, run_started: datetime, parts: tuple[int, ...] = (0,), tag: str = "") -> SheetPlace:
    """The folder and names of the sheets: part 0 is the main sheet, 1 and up the parts of Multi-Files; `tag` is the mark of a web
    address with a query string (D-027). The number of the naming scheme Based on the Folder name and of a taken name is added
    when the sheet is saved (take_name). Raises SheetNameError and OSError."""
    new_run(run_started)
    base = sheet_base(video, rules, tag)
    outer = base_folder(video, rules, mount_of(video))
    run = run_folder_for(outer, run_started) if rules.folder_per_run else None
    job = job_folder_for(outer / run if run is not None else outer, base) if rules.folder_per_job else None
    place = SheetPlace(sheet_folder(outer, run, job, rules.windows), tuple(base + part_text(part) for part in parts))
    for name in place.bases:
        sheet_file_name(name, first_number(rules), rules)  # a name the system does not allow fails before any frame is taken
    return place


def video_source(video: Video) -> str:
    """The text a saved sheet keeps of the video it was made from: the video's full path, or its web address (D-026 item 8)."""
    return os.path.abspath(video) if isinstance(video, Path) else str(video)


type SourceReader = Callable[[Path], str]  # the source a saved picture holds; "" when it holds none or cannot be read


_held_names: dict[str, int] = {}  # the names videos of this run are writing right now, and how many videos hold each
_written_sources: dict[str, str] = {}  # the video each name was given to in this run, for a format that keeps no video in the file
_run_mark: datetime | None = None  # the run those names belong to
_held_lock = threading.Lock()


def new_run(started: datetime) -> None:
    """A run that is not the one before it forgets which video got which name, so only the names of this run tell videos apart
    (D-026 item 5)."""
    global _run_mark
    with _held_lock:
        if _run_mark != started:
            _run_mark = started
            _written_sources.clear()


def _is_empty(path: Path) -> bool:
    """True when the file is there and holds nothing: a name held while a sheet is drawn, or left behind by a run that was
    killed."""
    try:
        return path.stat().st_size == 0
    except OSError:
        return False


def release_name(path: Path, remove_empty: bool = False) -> None:
    """The video is done with that name: its sheet is saved, or the save failed. Until then no other video takes the name, and
    what is in that file is not read, because it may be the other video's sheet of this very moment (D-026 item 5). A name two
    videos write at the same time (with neither Prevent collisions nor Incremental filenames, where the last one wins) is held
    until both are done. `remove_empty` after a save that failed: the file is removed only while it is still empty, so the sheet
    another video saved under that name in the meantime is never thrown away."""
    with _held_lock:
        key = str(path)
        left = _held_names.get(key, 0) - 1
        if left > 0:
            _held_names[key] = left
        else:
            _held_names.pop(key, None)
        if remove_empty and path.is_file() and _is_empty(path):
            try:
                path.unlink()
            except OSError:
                pass  # it stays behind; a later run sees an empty file and takes the name over


FREE, COLLISIONS, OVERWRITE = "free", "collisions", "overwrite"  # what a video may do with a name it asks for
MADE, STALE, MINE, OTHER, BUSY = "made", "stale", "mine", "other", "busy"  # what it got


def _hold(path: Path, source: str, read_source: SourceReader | None, mode: str, source_kept: bool = True) -> str:
    """Hold a name for this video and say what it is, in one step under the lock, so two videos never decide about one name at the
    same time (D-026 item 5):

    * "made": the name was free and an empty file now holds it;
    * "stale": an empty file left behind by a run that was killed, taken over;
    * "mine": a file that holds this video or no video at all, to be written over (`collisions`), or any file (`overwrite`);
    * "other": a sheet of another video; "busy": a video of this run is writing it right now. Neither is held.

    `mode` is FREE (only a name nothing is using), COLLISIONS (Prevent collisions) or OVERWRITE. Raises OSError."""
    with _held_lock:
        key = str(path)
        busy = _held_names.get(key, 0) > 0

        def hold(state: str) -> str:
            _held_names[key] = _held_names.get(key, 0) + 1
            if source:
                _written_sources[key] = source  # this run gave the name to this video, also after it lets the name go again
            return state

        if busy:
            return hold(MINE) if mode == OVERWRITE else BUSY
        try:
            with open(path, "x"):
                pass
        except FileExistsError:
            pass
        except OSError as error:
            if not path.exists():  # Windows says "permission denied", not "exists", for a folder of that name: taken too
                raise OSError(f"the sheet could not be saved in {path.parent} ({error.strerror or error})") from error
        else:
            return hold(MADE)
        if _is_empty(path):  # no sheet: only one copy of the program runs at a time (D-019), so it is from a run that was killed
            return hold(STALE)
        if mode == FREE:
            return OTHER
        if mode == OVERWRITE:
            return hold(MINE)
        held = read_source(path) if read_source is not None else ""
        if held:
            return hold(MINE) if held == source else OTHER
        if source_kept:
            return hold(MINE)  # a picture that holds no video is written over
        # the format keeps no video in the file (BMP, TIFF): a name another video of this run wrote is kept and this video takes
        # a number instead; a sheet from before this run is this video's own and is written over (D-026 item 5)
        written = _written_sources.get(key)
        return OTHER if written is not None and written != source else hold(MINE)


def existing_sheet(folder: Path, base: str, rules: NamingRules) -> Path | None:
    """The file that has the sheet's own name, whatever is in it; None when it is not there. Skip the video file if ALL output
    files already EXIST looks at the names only, as the reference program does: what the file holds is not read (D-026 item 8)."""
    path = folder / sheet_file_name(base, None, rules)
    # an empty file is no sheet: it holds a name for a video that is still running, or was left behind by a run that was killed
    return path if path.exists() and not _is_empty(path) else None


def existing_sheets(place: SheetPlace, rules: NamingRules) -> list[Path] | None:
    """Skip the video file if ALL output files already EXIST: the existing file of every name of the place, in order; None when one
    is missing. Never skips with the naming scheme Based on the Folder name, whose number is only known while saving (D-026 item
    8)."""
    if rules.naming is Naming.FOLDER_NAME:
        return None
    found: list[Path] = []
    for base in place.bases:
        path = existing_sheet(place.folder, base, rules)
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


def take_name(folder: Path, base: str, rules: NamingRules, source: str = "", read_source: SourceReader | None = None,
              scheme: bool = False) -> tuple[Path, bool]:
    """The file the sheet is written to, and whether it was made here empty to hold the name, so two videos at the same time never
    get the same name (D-026 item 5). The name itself when it is free. When it is taken:

    1. the naming scheme Based on the Folder name counts "Holiday_0001" up to the first free number, before any of the following;
       `scheme` says this is a sheet, which gets that number; a frame file and the combined picture are named after the sheet and
       get none;
    2. Incremental filenames takes the first free "clip.mp4_(COPY_0001)", and never overwrites;
    3. Prevent collisions overwrites the file when the sheet there holds this video or holds no video at all, and otherwise takes
       the first "clip.mp4_(COPY_0001)" that is free or holds this video; with a format that keeps no video in the file (BMP,
       TIFF) a name another video of this run wrote counts as another video's, and anything older as this video's own;
    4. with neither of those on, the file is overwritten.

    Raises OSError and SheetNameError."""
    def numbered_path(number: int) -> Path:
        return folder / sheet_file_name(base, number, rules)

    def hold(path: Path, mode: str) -> str:
        return _hold(path, source, read_source, mode, rules.source_kept)

    if scheme and rules.naming is Naming.FOLDER_NAME:
        for number in range(1, LAST_COPY + 1):
            path = folder / sheet_file_name(scheme_numbered(base, number), None, rules)
            if hold(path, FREE) in (MADE, STALE):
                return path, True
        raise SheetNameError(f"{folder} holds a sheet of every number up to {LAST_COPY} of the naming scheme")
    plain = folder / sheet_file_name(base, first_number(rules), rules)
    if rules.numbered:  # Incremental filenames: the first name nothing is using, never written over
        if hold(plain, FREE) in (MADE, STALE):
            return plain, True
        number = next_number(first_number(rules))
        while number <= LAST_COPY:
            if hold(numbered_path(number), FREE) in (MADE, STALE):
                return numbered_path(number), True
            number = next_number(number)
        raise SheetNameError(f"{folder} holds a sheet of every number up to {LAST_COPY} of \"{base}\"")
    if rules.prevent_collisions:
        state = hold(plain, COLLISIONS)
        if state in (MADE, STALE):
            return plain, True
        if state is MINE:  # the sheet there is of this video, or holds no video at all
            return plain, False
        number = next_number(first_number(rules))
        while number <= LAST_COPY:  # the first number that is free or holds this video (OTHER and BUSY are another video's)
            state = hold(numbered_path(number), COLLISIONS)
            if state in (MADE, STALE):
                return numbered_path(number), True
            if state is MINE:
                return numbered_path(number), False
            number = next_number(number)
        raise SheetNameError(f"{folder} holds a sheet of another video under every number up to {LAST_COPY} of \"{base}\"")
    return plain, hold(plain, OVERWRITE) in (MADE, STALE)  # the file is written over, whatever is in it


def copy_date(video: Path, sheet: Path) -> None:
    """Save files with the original Date/Time: the sheet gets the video's date and time of the last change, on Linux and Windows.
    Raises OSError with a message."""
    try:
        times = os.stat(video)
        os.utime(sheet, ns=(times.st_atime_ns, times.st_mtime_ns))
    except OSError as error:
        raise OSError(f"the video's date and time could not be set on {sheet} ({error.strerror or error})") from error
