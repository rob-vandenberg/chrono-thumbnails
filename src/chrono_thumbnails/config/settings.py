"""The settings of the program itself, apart from the profiles: the last folder and profile, the number of videos at the same time,
the window sizes, and the fields of the shared pages of the Settings window, the same for every profile (D-017, D-029). A missing or damaged file gives the defaults; it never stops the program, and a
bad value falls back to its default with a problem line for the person."""
import json
import os
import tempfile
from dataclasses import dataclass, field, fields
from pathlib import Path

from chrono_thumbnails.config.choices import program_choices
from chrono_thumbnails.config.fields import BY_KEY, PROGRAM_FIELDS, FieldValue, default_of
from chrono_thumbnails.config.profile import SETTINGS_FILE_NAME, FieldValues, checked, config_folder
from chrono_thumbnails.config.shortcuts import checked_shortcuts, default_shortcuts
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "settings.py 3.1.158"

# --- Version history ----------------------------------------------------
# v3.1.158: The keys of every action (D-039)
# v3.1.147: A setting not stored takes default_of: the language the computer's (D-037)
# v3.0.132: The default shape of the drawing pane's sample video is one constant (D-034)
# v3.0.130: A window's place is kept by a fixed key of its own, never its title (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.100: Every setting of the program under "program"; the old "environment" part is still read; the sheets that exist as
#           two choices, by the old rule; the drawing pane of the Settings window keeps its state (D-029)
# v1.0.75: Every window's place and size are kept, so each one opens again where it was left (D-017)
# v0.0.30: The profile window's size is kept with the layout it belongs to, so a new layout opens at its own natural size (D-015)
# v0.0.29: The profile window's size is kept as profile_window_geometry; the old editor_window_geometry is kept unread (D-015)
# v0.0.13: The widths of the item list's columns (D-018)
# v0.0.4: The fields of the Settings window under "program", those of the Environment window under "environment" (D-017)
# v0.0.3: The project is called Chrono Thumbnails
# v0.0.2: A number too long to read gives the defaults
# v0.0.1: Initial


SKETCH_SHAPE = "16:9"  # the shape of the drawing pane's sample video when none was kept (D-029, D-034)


def default_parallel() -> int:
    return max(1, os.cpu_count() or 1)


@dataclass
class ProgramSettings(FieldValues):
    """The fields of the shared pages of the Settings window."""

    values: dict[str, FieldValue] = field(default_factory=lambda: {spec.key: default_of(spec) for spec in PROGRAM_FIELDS})


@dataclass
class Settings:
    last_folder: str = ""
    include_subfolders: bool = True
    last_profile: str = ""
    parallel_videos: int = field(default_factory=default_parallel)
    main_window_geometry: str = ""  # Qt's saved geometry, as base64
    profile_window_geometry: str = ""  # editor_window_geometry before 0.0.29, kept unread: the window opens once at its natural size
    profile_window_layout: int = 0  # the layout of the profile window that size belongs to; a size of another layout is not used
    item_columns: list[int] = field(default_factory=list)  # the widths of the item list's columns; empty gives the program's own
    window_places: dict[str, str] = field(default_factory=dict)  # where each window stood and how large it was, by a fixed key of its own (D-017, D-034)
    sketch_open: bool = True  # the drawing pane of the Settings window is open (D-029)
    sketch_width: int = 0  # its width in pixels; 0 gives its own
    sketch_seconds: int = 5400  # the length of the video it draws for, in seconds
    sketch_shape: str = SKETCH_SHAPE  # and that video's shape
    shortcuts: dict[str, list[str]] = field(default_factory=default_shortcuts)  # the keys of every action (D-039)
    program: ProgramSettings = field(default_factory=ProgramSettings)
    problems: list[str] = field(default_factory=list)  # one line per program setting that fell back to its default; never saved
    unknown: dict[str, object] = field(default_factory=dict)  # entries of a newer version, kept unchanged
    unknown_program: dict[str, object] = field(default_factory=dict)  # program settings of a newer version, kept unchanged
    unknown_environment: dict[str, object] = field(default_factory=dict)  # Environment settings of a newer version, kept unchanged


_NOT_STORED_AS_THEY_ARE = ("program", "problems", "unknown", "unknown_program", "unknown_environment")
# the entries of settings.json that are fields of Settings, in their order: read from the class, so a new one is never forgotten (D-034)
KNOWN: tuple[str, ...] = tuple(entry.name for entry in fields(Settings) if entry.name not in _NOT_STORED_AS_THEY_ARE)
ITEM_COLUMNS = 5


def settings_file() -> Path:
    return config_folder() / SETTINGS_FILE_NAME


def load_settings() -> Settings:
    settings = Settings()
    try:
        data = json.loads(settings_file().read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):  # ValueError covers damaged text and numbers too long to read
        return settings
    if not isinstance(data, dict):
        return settings
    for name in KNOWN:
        value = data.get(name)
        if type(value) is type(getattr(settings, name)):
            setattr(settings, name, value)
    settings.unknown = {str(name): value for name, value in data.items() if name not in (*KNOWN, "program", "environment")}
    if settings.parallel_videos < 1:
        settings.parallel_videos = default_parallel()
    settings.shortcuts = checked_shortcuts(data.get("shortcuts"))
    places = settings.window_places  # a damaged place is simply dropped: a window then opens at its own size (OR-4)
    settings.window_places = {str(name): value for name, value in places.items() if isinstance(value, str)} if isinstance(places, dict) else {}
    widths = settings.item_columns
    if len(widths) != ITEM_COLUMNS or not all(type(width) is int and 0 < width < UNUSABLE_COLUMN_WIDTH for width in widths):
        settings.item_columns = []  # damaged widths give the program's own; they are a convenience, not worth a problem line
    # before 2.0.100 part of them stood under "environment"; it is read first, so a value under "program" counts (D-029)
    sections = [(section, unknown, data.get(section)) for section, unknown in (("environment", settings.unknown_environment),
                                                                                ("program", settings.unknown_program))]
    found = {str(key): value for _, _, stored in sections if isinstance(stored, dict) for key, value in stored.items()}
    choices = program_choices(found)
    for section, unknown, stored in sections:
        if not isinstance(stored, dict):
            continue
        if section == "program":
            stored = {**choices, **stored}
        for key, value in stored.items():
            spec = BY_KEY.get(str(key))
            if spec is None:
                unknown[str(key)] = value
                continue
            if not spec.program:
                continue
            good = checked(spec, value)
            if good is None:
                settings.problems.append(_('{tab}: {name} had an unusable value; it is back at its default').format(tab=_(spec.tab), name=_(spec.name)))
            else:
                settings.program.values[spec.key] = good
    return settings


UNUSABLE_COLUMN_WIDTH = 100_000  # a stored column width this large is damage in the file, not a width a person dragged (OR-4)


def save_settings(settings: Settings) -> None:
    """Raises OSError when the file cannot be written."""
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, object] = {**settings.unknown, **{name: getattr(settings, name) for name in KNOWN}}
    data["program"] = {**settings.unknown_program, **settings.program.values}  # every setting of the program (D-029)
    if settings.unknown_environment:  # what an older or newer version kept there stays
        data["environment"] = dict(settings.unknown_environment)
    # a file of its own beside it, removed again when the write fails, as a profile is saved: a full disk leaves no half file behind
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".settings.saving-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
