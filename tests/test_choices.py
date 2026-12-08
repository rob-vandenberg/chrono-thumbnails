import itertools
import json

import pytest

from chrono_thumbnails.config.choices import (bars_in_background, extends, main_sheet_too, numbered, prevent_collisions, profile_choices,
                                              program_choices, several_sheets, skip_existing)
from chrono_thumbnails.config.profile import Profile, config_folder, profile_from_json
from chrono_thumbnails.config.settings import load_settings, save_settings, settings_file

# --- Version ------------------------------------------------------------
__version__ = "test_choices.py 2.0.112"

# --- Version history ----------------------------------------------------
# v2.0.112: The comment names the field by its shorter words
# v2.0.100: Initial: the merged choices of the Settings window and the conversion of older profiles and settings (D-029)


def old_tile_height(original: bool, fit: bool, force: bool, auto: bool) -> str:
    """The tile height of 1.2.87, written out as its own code read it: the first of the four that is on counts, else the fixed one."""
    if original:
        return "original"
    if fit:
        return "fit_sheet"
    if force:
        return "force_16_9"
    if auto:
        return "video_shape"
    return "fixed"


@pytest.mark.parametrize("flags", list(itertools.product([False, True], repeat=4)))
def test_every_old_tile_height_becomes_the_choice_that_counted(flags: tuple[bool, bool, bool, bool]) -> None:
    # D-029, D-022: As Original, Fit Screen, Force 16:9, Auto Height in that order; none of them: the fixed Tile Height
    original, fit, force, auto = flags
    stored = {"simple_as_original": original, "simple_fit_screen": fit, "simple_force_16_9": force, "simple_auto_height": auto}
    assert profile_choices(stored, False)["tile_height"] == old_tile_height(*flags)


def test_an_old_profile_without_the_height_fields_had_auto_height() -> None:
    # D-015: Auto Height was on by default, the other three off
    assert profile_choices({}, False)["tile_height"] == "video_shape"


@pytest.mark.parametrize(("extend", "multi", "main", "expected"), [
    (False, False, False, "leave_out"), (False, False, True, "leave_out"), (False, True, False, "leave_out"), (False, True, True, "leave_out"),
    (True, False, False, "grow"), (True, False, True, "grow"),
    (True, True, False, "several"), (True, True, True, "several_and_all")])
def test_every_old_overflow_becomes_one_choice_and_reads_as_before(extend: bool, multi: bool, main: bool, expected: str) -> None:
    # D-029: Extend the matrix, Multi-Files of the program and Make the main screenlist become "When they do not fit"
    choice = profile_choices({"specific_step_extend": extend, "main_screenlist": main}, multi)["overflow"]
    assert choice == expected
    profile = Profile("x")
    profile.set("overflow", choice)
    assert extends(profile) == extend  # the engine reads what 1.2.87 read
    assert several_sheets(profile) == (extend and multi)
    assert main_sheet_too(profile) == (extend and multi and main)


@pytest.mark.parametrize("use_background", [False, True])
def test_the_colour_of_the_16_9_bars_becomes_a_choice(use_background: bool) -> None:
    choice = profile_choices({"background_for_16_9": use_background}, False)["bars_in"]
    profile = Profile("x")
    profile.set("bars_in", choice)
    assert bars_in_background(profile) == use_background


@pytest.mark.parametrize(("skip", "numbers", "prevent"), list(itertools.product([False, True], repeat=3)))
def test_every_old_way_of_naming_becomes_two_choices_that_read_as_before(skip: bool, numbers: bool, prevent: bool) -> None:
    # D-029: Skip switched Incremental filenames off; Incremental filenames went before Prevent collisions
    found = program_choices({"skip_existing": skip, "numbered_names": numbers, "prevent_collisions": prevent})
    settings = load_settings()
    settings.program.set("existing_sheets", found["existing_sheets"])
    settings.program.set("name_taken", found["name_taken"])
    assert skip_existing(settings.program) == skip
    assert numbered(settings.program) == (numbers and not skip)
    assert prevent_collisions(settings.program) == (prevent and not (numbers and not skip))


def test_a_choice_that_is_stored_is_never_taken_from_the_old_fields() -> None:
    stored = {"tile_height": "fixed", "simple_as_original": True, "overflow": "grow", "specific_step_extend": False, "bars_in": "black",
              "background_for_16_9": True}
    assert profile_choices(stored, True) == {}
    assert program_choices({"existing_sheets": "skip", "name_taken": "overwrite", "skip_existing": False, "numbered_names": True}) == {}


def test_an_old_profile_takes_multi_files_from_the_old_settings_file_and_keeps_its_old_fields() -> None:
    # D-029: Multi-Files was the same for every profile; at the first start of 2.0.100 it goes into every profile
    config_folder().mkdir(parents=True, exist_ok=True)
    (config_folder() / "settings.json").write_text(json.dumps({"program": {"multi_files_on": True}}), encoding="utf-8")
    old = json.dumps({"values": {"specific_step_extend": True, "main_screenlist": True, "simple_force_16_9": True}})
    loaded = profile_from_json("Old", old)
    assert loaded.problems == []
    assert loaded.profile.text("overflow") == "several_and_all" and loaded.profile.text("tile_height") == "force_16_9"
    assert loaded.profile.unknown["specific_step_extend"] is True  # kept unread, as every unknown key (D-007)
    (config_folder() / "settings.json").write_text("{damaged", encoding="utf-8")
    assert profile_from_json("Old", old).profile.text("overflow") == "grow"  # a damaged file meant Multi-Files off, as it did


def test_old_settings_under_environment_and_program_become_the_choices_and_are_written_under_program() -> None:
    # D-029: before 2.0.100 the Environment window's fields stood under "environment"
    settings_file().parent.mkdir(parents=True, exist_ok=True)
    settings_file().write_text(json.dumps({"environment": {"own_folder_on": True, "own_folder": "/sheets"},
                                           "program": {"skip_existing": True, "numbered_names": True, "prevent_collisions": True}}),
                               encoding="utf-8")
    settings = load_settings()
    assert settings.problems == []
    assert settings.program.flag("own_folder_on") and settings.program.text("own_folder") == "/sheets"
    assert (settings.program.text("existing_sheets"), settings.program.text("name_taken")) == ("skip", "number_other")
    save_settings(settings)
    written = json.loads(settings_file().read_text(encoding="utf-8"))
    assert written["program"]["own_folder"] == "/sheets" and written["program"]["name_taken"] == "number_other"
    assert load_settings().program.values == settings.program.values
