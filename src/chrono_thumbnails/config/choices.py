"""The settings that are one choice in the Settings window, where older versions had several on/off fields with a rule between them
(D-029): what the engine reads from each choice, and how the fields of an older profile or settings file become the choice, by exactly
the rule those versions followed, so every sheet stays as it was."""
from collections.abc import Mapping
from typing import Protocol

from chrono_thumbnails.config.fields import FieldValue

# --- Version ------------------------------------------------------------
__version__ = "choices.py 2.0.100"

# --- Version history ----------------------------------------------------
# v2.0.100: Initial: the tile height, the frames that do not fit, and the sheets that exist (D-029)

OLD_HEIGHTS: tuple[tuple[str, str], ...] = (("simple_as_original", "original"), ("simple_fit_screen", "fit_sheet"),
                                            ("simple_force_16_9", "force_16_9"), ("simple_auto_height", "video_shape"))  # the old order: the first on counts
SEVERAL: frozenset[str] = frozenset({"several", "several_and_all"})


class Values(Protocol):
    """Anything that reads its fields as kinds: a profile or the program's settings."""

    def text(self, key: str) -> str: ...


def tile_height(values: Values) -> str:
    return values.text("tile_height")


def extends(profile: Values) -> bool:
    """The grid grows, or more sheets are made, for frames that do not fit (old: Extend the matrix)."""
    return profile.text("overflow") != "leave_out"


def several_sheets(profile: Values) -> bool:
    """Several sheets of the profile's grid (old: Multi-Files)."""
    return profile.text("overflow") in SEVERAL


def main_sheet_too(profile: Values) -> bool:
    """Beside the parts, the one sheet with every frame (old: Make the main screenlist)."""
    return profile.text("overflow") == "several_and_all"


def bars_in_background(profile: Values) -> bool:
    """The bars of 16:9 in the background colour (old: Use it for 16:9)."""
    return profile.text("bars_in") == "background"


def skip_existing(program: Values) -> bool:
    return program.text("existing_sheets") == "skip"


def numbered(program: Values) -> bool:
    """Always a new number (old: Incremental filenames, which did nothing while Skip was on)."""
    return program.text("name_taken") == "number_always" and not skip_existing(program)


def prevent_collisions(program: Values) -> bool:
    """A number when the name holds another video's sheet (old: Prevent collisions)."""
    return program.text("name_taken") == "number_other"


def _on(stored: Mapping[str, object], key: str, default: bool) -> bool:
    value = stored.get(key, default)
    return value if isinstance(value, bool) else default


def profile_choices(stored: Mapping[str, object], multi_files: bool) -> dict[str, FieldValue]:
    """The choices an older profile file lacks, from its old fields; `multi_files` is the old Multi-Files of the program, which
    was the same for every profile. A choice the file already holds is not touched."""
    found: dict[str, FieldValue] = {}
    if "tile_height" not in stored:
        defaults = {"simple_as_original": False, "simple_fit_screen": False, "simple_force_16_9": False, "simple_auto_height": True}
        found["tile_height"] = next((value for key, value in OLD_HEIGHTS if _on(stored, key, defaults[key])), "fixed")
    if "bars_in" not in stored:
        found["bars_in"] = "background" if _on(stored, "background_for_16_9", False) else "black"
    if "overflow" not in stored:
        if not _on(stored, "specific_step_extend", False):
            found["overflow"] = "leave_out"
        elif not multi_files:
            found["overflow"] = "grow"
        else:
            found["overflow"] = "several_and_all" if _on(stored, "main_screenlist", False) else "several"
    return found


def program_choices(stored: Mapping[str, object]) -> dict[str, FieldValue]:
    """The choices an older settings file lacks, from its old fields. Skip switched Incremental filenames off, and Incremental
    filenames went before Prevent collisions: with Skip, Incremental filenames and Prevent collisions all on, Prevent collisions
    was the rule that counted."""
    found: dict[str, FieldValue] = {}
    skip = _on(stored, "skip_existing", False)
    if "existing_sheets" not in stored:
        found["existing_sheets"] = "skip" if skip else "make_again"
    if "name_taken" not in stored:
        numbers, prevent = _on(stored, "numbered_names", False), _on(stored, "prevent_collisions", False)
        if numbers and not (skip and prevent):  # with Skip on it did nothing, so the choice is kept for when Skip goes off
            found["name_taken"] = "number_always"
        elif prevent:
            found["name_taken"] = "number_other"
        else:
            found["name_taken"] = "overwrite"
    return found
