"""A profile: a name and a value for every field of fields.py, kept as one JSON file in the profile folder (decision D-012).

A profile file is input that may be old, new or damaged: a field it lacks gets its default, a field this version does not know is
kept as it is and written back, and a value of the wrong kind falls back to its default with a problem line for the person (D-007).
"""
import errno
import json
import math
import os
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from chrono_thumbnails.config.choices import profile_choices
from chrono_thumbnails.config.fields import BY_KEY, PROFILE_FIELDS, Field, FieldValue, Kind
from chrono_thumbnails.core.language import _
from chrono_thumbnails.core.sheetname import name_problem

# --- Version ------------------------------------------------------------
__version__ = "profile.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: The settings folder's name is one constant, shared with Factory reset; export_path: the file an export writes (D-034)
# v3.0.131: Why a file could not be read, in plain translated words; on Windows a profile name follows the Windows rules (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.100: An older profile gets the tile height, the frames that do not fit and Multi-Files as one choice each, by the old rule (D-029); a rename may change
#           the case of the name alone, also on Windows
# v0.0.61: Import and Export: a profile read from and written to a file the person chooses; a file that is no profile is refused (D-027)
# v0.0.49: On Windows the settings live in %APPDATA%\chrono-thumbnails; the folder of before is moved there once (D-012)
# v0.0.4: A profile holds only the values of the sheet; the program's settings in an older profile are kept unread (D-017)
# v0.0.3: The project is called Chrono Thumbnails
# v0.0.2: Numbers too large for Qt or too long to read fall back to their default; a leftover temporary file is no profile
# v0.0.1: Initial

FORMAT_VERSION: int = 1
SUFFIX: str = ".json"
LONGEST_NAME_BYTES = 200  # a profile name's file must fit the 255 bytes a file name may have, with room for the suffix
SETTINGS_FILE_NAME: str = "settings.json"  # the program's own settings, in the settings folder
SETTINGS_FOLDER_NAME: str = "chrono-thumbnails"  # the settings folder's own name; Factory reset deletes only a folder of this name (D-034)
COLOUR = re.compile(r"#[0-9a-fA-F]{6}")
QT_INT_LIMIT: int = 2**31 - 1


def config_folder(platform: str = sys.platform) -> Path:
    """The settings folder (D-012): XDG_CONFIG_HOME when set; else ~/.config on Linux and %APPDATA% on Windows. A Windows folder from
    before 0.0.49, in ~/.config, is moved there once; when it cannot be moved, it stays in use, so no setting or profile is lost."""
    configured = os.environ.get("XDG_CONFIG_HOME")
    if configured:
        return Path(configured) / SETTINGS_FOLDER_NAME
    if platform != "win32":
        return Path.home() / ".config" / SETTINGS_FOLDER_NAME
    folder = Path(os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")) / SETTINGS_FOLDER_NAME
    old = Path.home() / ".config" / SETTINGS_FOLDER_NAME
    if not folder.exists() and old.is_dir():
        try:
            folder.parent.mkdir(parents=True, exist_ok=True)
            os.replace(old, folder)
        except OSError:
            return old
    return folder


def profile_folder() -> Path:
    return config_folder() / "profiles"


def checked(spec: Field, value: object) -> FieldValue | None:
    """The value when it fits the field's kind, else None."""
    match spec.kind:
        case Kind.BOOL:
            return value if isinstance(value, bool) else None
        case Kind.INT:  # Qt takes whole numbers of 32 bits: a larger one cannot be drawn or shown
            return value if isinstance(value, int) and not isinstance(value, bool) and -QT_INT_LIMIT <= value <= QT_INT_LIMIT else None
        case Kind.FLOAT:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                try:
                    number = float(value)
                except OverflowError:
                    return None
                return number if math.isfinite(number) else None
            return None
        case Kind.CHOICE:
            return value if isinstance(value, str) and value in {choice for choice, _ in spec.choices} else None
        case Kind.COLOUR:
            return value.lower() if isinstance(value, str) and COLOUR.fullmatch(value) else None
        case Kind.TEXT | Kind.FONT | Kind.PATH:
            return value if isinstance(value, str) else None


class FieldValues:
    """Values of fields, read back as the kind of their field; a profile and the program's settings both hold them."""

    values: dict[str, FieldValue]

    def set(self, key: str, value: FieldValue) -> None:
        if key not in self.values:
            raise KeyError(_('{key} is no field here').format(key=key))
        good = checked(BY_KEY[key], value)
        if good is None:
            raise ValueError(_('{value!r} does not fit the field {key}').format(value=value, key=key))
        self.values[key] = good

    def flag(self, key: str) -> bool:
        value = self.values[key]
        if isinstance(value, bool):
            return value
        raise TypeError(f"{key} holds {value!r}, not a yes or no")  # every value was checked on its way in: a fault of the program (D-034)

    def whole(self, key: str) -> int:
        value = self.values[key]
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        raise TypeError(f"{key} holds {value!r}, not a whole number")

    def number(self, key: str) -> float:
        value = self.values[key]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
        raise TypeError(f"{key} holds {value!r}, not a number")

    def text(self, key: str) -> str:
        value = self.values[key]
        if isinstance(value, str):
            return value
        raise TypeError(f"{key} holds {value!r}, not a text")



@dataclass
class Profile(FieldValues):
    """The values of the sheet (OR-2): the program's own settings are not part of it (D-017)."""

    name: str
    values: dict[str, FieldValue] = field(default_factory=lambda: {spec.key: spec.default for spec in PROFILE_FIELDS})
    unknown: dict[str, object] = field(default_factory=dict)  # fields of a newer version, or settings of the program, kept unchanged

    def copy(self, name: str) -> "Profile":
        return Profile(name, dict(self.values), dict(self.unknown))


@dataclass(frozen=True)
class LoadedProfile:
    profile: Profile
    problems: list[str]  # one line per value that fell back to its default, for the person


def profile_from_json(name: str, text: str) -> LoadedProfile:
    profile = Profile(name)
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):  # ValueError also covers a number too long to read
        return LoadedProfile(profile, [_('{name}: the profile file is damaged; every value is back at its default').format(name=name)])
    stored = data.get("values") if isinstance(data, dict) else None
    if not isinstance(stored, dict):
        return LoadedProfile(profile, [_('{name}: the profile file holds no values; every value is back at its default').format(name=name)])
    problems: list[str] = []
    old_multi_files = _old_multi_files() if "overflow" not in stored and stored.get("specific_step_extend") is True else False
    stored = {**profile_choices(stored, old_multi_files), **stored}  # the old fields themselves are kept, unread (D-029)
    for key, value in stored.items():
        key = str(key)
        spec = BY_KEY.get(key)
        if spec is None or spec.program:  # a program setting in a profile of version 0.0.5 or older is kept, never read
            profile.unknown[key] = value
            continue
        good = checked(spec, value)
        if good is None:
            problems.append(_('{profile}: {field} had an unusable value; it is back at its default').format(profile=name, field=_(spec.name)))
        else:
            profile.values[key] = good
    return LoadedProfile(profile, problems)


def _old_multi_files() -> bool:
    """Multi-Files as settings.json of a version before 2.0.100 holds it, the same for every profile then; it now belongs to each
    profile (D-029). A missing or damaged file means off, as it did."""
    try:
        data = json.loads((config_folder() / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError, UnicodeDecodeError):
        return False
    program = data.get("program") if isinstance(data, dict) else None
    return isinstance(program, dict) and program.get("multi_files_on") is True


def profile_to_json(profile: Profile) -> str:
    values: dict[str, object] = {**profile.unknown, **profile.values}
    return json.dumps({"format": FORMAT_VERSION, "name": profile.name, "values": values}, indent=2, ensure_ascii=False) + "\n"


class ProfileFileError(ValueError):
    """A file chosen for Import holds no profile; the message says why, for the person."""


IMPORTED_NAME: str = "Imported"  # the name of an imported profile when neither the file nor its name gives a usable one


def import_profile(text: str, file_name: str) -> LoadedProfile:
    """The profile in the text of a file chosen for Import, checked as a loaded profile is (D-012): a value of the wrong kind falls
    back to its default with a problem line, a field this version does not know is kept. Its name is the one in the file, else the
    file's name without .json. Raises ProfileFileError when the text is no profile: no JSON, or no values in it (D-027)."""
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        raise ProfileFileError(_("the file is no profile: it is not a JSON file")) from None
    if not isinstance(data, dict) or not isinstance(data.get("values"), dict):
        raise ProfileFileError(_("the file is no profile: it holds no profile values"))
    stored = data.get("name")
    stem = Path(file_name).stem if Path(file_name).suffix == SUFFIX else Path(file_name).name
    name = next((candidate for candidate in (stored, stem) if isinstance(candidate, str) and valid_name(candidate)), IMPORTED_NAME)
    return profile_from_json(name, text)


def export_profile(profile: Profile, path: Path) -> None:
    """Export: the profile as a profile file at the place the person chose (D-027). Raises OSError."""
    path.write_text(profile_to_json(profile), encoding="utf-8")


def export_path(chosen: str) -> Path:
    """The file an export writes: the name the person chose, with SUFFIX added when it has no extension of its own (D-027)."""
    return Path(chosen) if Path(chosen).suffix else Path(chosen + SUFFIX)


def file_of(name: str) -> Path:
    return profile_folder() / (name + SUFFIX)


def valid_name(name: str) -> bool:
    """A name that can be a file name of its own: not empty, no slash, no leading dot, no zero byte; on Windows also none of the
    characters, endings and device names Windows refuses (D-034)."""
    stripped = name.strip()
    return (bool(stripped) and stripped == name and "/" not in name and "\0" not in name and not name.startswith(".")
            and len(name.encode()) <= LONGEST_NAME_BYTES and windows_name_problem(name) is None)


def windows_name_problem(name: str) -> str | None:
    """On Windows, why Windows refuses this profile name, as a whole sentence in the language in use; None elsewhere, or when it may."""
    if sys.platform != "win32":
        return None
    problem = name_problem(name, windows=True)
    return problem.format(what=_("The profile name"), name=name) if problem is not None else None


def list_profiles() -> list[str]:
    folder = profile_folder()
    try:
        return sorted((path.stem for path in folder.iterdir() if path.suffix == SUFFIX and path.is_file() and valid_name(path.stem)), key=str.casefold)
    except OSError:
        return []


def reason_of(error: BaseException) -> str:
    """Why a file could not be read or written, in plain words of the language in use, never the name of a Python error (D-034)."""
    if isinstance(error, FileNotFoundError):
        return _("the file is not there")
    if isinstance(error, PermissionError):
        return _("there is no permission for it")
    if isinstance(error, IsADirectoryError):
        return _("it is a folder, not a file")
    if isinstance(error, UnicodeError):
        return _("it is not a text file")
    if isinstance(error, OSError) and error.errno == errno.ENOSPC:
        return _("the disk is full")
    if isinstance(error, OSError) and error.strerror:
        return error.strerror  # the system's own words
    return str(error) or _("an unknown error")


def load_profile(name: str) -> LoadedProfile:
    try:
        text = file_of(name).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return LoadedProfile(Profile(name), [_('{name}: the profile could not be read ({reason}); every value is at its default').format(name=name, reason=reason_of(error))])
    return profile_from_json(name, text)


def save_profile(profile: Profile) -> None:
    """Written to a temporary file first and then put in place, so a crash never leaves half a profile. Raises OSError."""
    if not valid_name(profile.name):
        raise ValueError(_('{name!r} cannot be a profile name').format(name=profile.name))
    folder = profile_folder()
    folder.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, prefix=".saving-", suffix=SUFFIX)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(profile_to_json(profile))
        os.replace(temporary, file_of(profile.name))
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def delete_profile(name: str) -> None:
    file_of(name).unlink(missing_ok=True)


def rename_profile(old: str, new: str) -> None:
    if not valid_name(new):
        raise ValueError(_('{new!r} cannot be a profile name').format(new=new))
    if file_of(new).exists() and not (new.casefold() == old.casefold() and file_of(new).samefile(file_of(old))):
        raise FileExistsError(_('a profile named {new} already exists').format(new=new))  # a change of case alone is a rename, also on Windows
    os.rename(file_of(old), file_of(new))
