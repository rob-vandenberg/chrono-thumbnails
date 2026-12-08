import json
from pathlib import Path

import pytest

from chrono_thumbnails.config.fields import BY_KEY, FIELDS, Kind
from chrono_thumbnails.config import profile
from chrono_thumbnails.config.profile import (Profile, delete_profile, file_of, list_profiles, load_profile, profile_folder, profile_from_json,
                                                   profile_to_json, rename_profile, save_profile, valid_name)
from chrono_thumbnails.config.settings import Settings, load_settings, save_settings, settings_file

# --- Version ------------------------------------------------------------
__version__ = "test_profile.py 2.0.100"

# --- Version history ----------------------------------------------------
# v2.0.100: The program settings of the sheets that exist are one choice (D-029)
# v0.0.49: The settings folder per system; the Windows folder of before is moved to %APPDATA% once
# v0.0.20: The header fields that left for the header text are kept unread in an older profile (D-020)
# v0.0.13: Damaged widths of the item list's columns give the program's own (D-018)
# v0.0.4: Program settings live in settings.json; a profile holds none (D-017)
# v0.0.3: The project is called Chrono Thumbnails
# v0.0.2: Numbers too long or too large, leftover temporary files
# v0.0.1: Initial


def test_every_field_has_a_default_of_its_own_kind_and_a_unique_key() -> None:
    # decision D-007 and OR-2: every value of the sheet is a field of the profile, every Settings value one of the program (D-017)
    assert len(BY_KEY) == len(FIELDS)
    fresh = Profile("x")
    program = Settings().program
    for spec in FIELDS:
        assert (program if spec.program else fresh).values[spec.key] == spec.default
        if spec.kind is Kind.CHOICE:
            assert spec.default in {value for value, _ in spec.choices}


def test_a_profile_comes_back_as_it_was_saved(settings_folder_of_the_test: Path) -> None:
    profile = Profile("Mine")
    profile.set("sheet_max_width", 2560)
    profile.set("cut_end_unit", "percent")
    profile.set("header_colour", "#ABCDEF")
    save_profile(profile)
    loaded = load_profile("Mine")
    assert loaded.problems == []
    assert loaded.profile.values == {**Profile("x").values, "sheet_max_width": 2560, "cut_end_unit": "percent", "header_colour": "#abcdef"}
    assert file_of("Mine").parent == settings_folder_of_the_test / "chrono-thumbnails" / "profiles"


def test_an_older_file_gets_defaults_and_a_newer_field_is_kept() -> None:
    # decision D-007: profile files stay usable across versions
    loaded = profile_from_json("Old", json.dumps({"format": 1, "values": {"margin": 9, "a_field_of_a_newer_version": [1, 2]}}))
    assert loaded.profile.values["margin"] == 9
    assert loaded.profile.values["gap_width"] == BY_KEY["gap_width"].default
    assert json.loads(profile_to_json(loaded.profile))["values"]["a_field_of_a_newer_version"] == [1, 2]


def test_the_header_fields_of_an_older_profile_are_kept_unread_and_the_header_text_gets_its_default() -> None:
    # D-020: the tick boxes, Stamp Details, File size and Comment became the header text; an older profile still loads cleanly
    old = {"header_on": False, "show_fps": True, "size_unit": "mb", "comment_text": "mine", "margin": 7}
    loaded = profile_from_json("Old", json.dumps({"format": 1, "values": old}))
    assert loaded.problems == [] and loaded.profile.values["margin"] == 7
    assert loaded.profile.values["header_template"] == BY_KEY["header_template"].default
    assert all(key not in loaded.profile.values for key in ("header_on", "show_fps", "size_unit", "comment_text"))
    assert {key: value for key, value in json.loads(profile_to_json(loaded.profile))["values"].items() if key in old} == old


@pytest.mark.parametrize(("key", "value"), [("margin", "5"), ("margin", True), ("margin", 2.5), ("time_on", 1), ("grid_mode", "spiral"),
                                            ("header_colour", "red"), ("max_seconds_between_frames", "inf"), ("header_font", None)])
def test_a_value_of_the_wrong_kind_falls_back_to_its_default_with_a_problem(key: str, value: object) -> None:
    loaded = profile_from_json("Odd", json.dumps({"values": {key: value}}))
    assert loaded.profile.values[key] == BY_KEY[key].default
    assert len(loaded.problems) == 1


@pytest.mark.parametrize("text", ["", "{", "[]", "null", json.dumps({"values": []}), "[" * 100000])
def test_a_damaged_file_gives_the_defaults_and_a_problem(text: str) -> None:
    loaded = profile_from_json("Broken", text)
    assert loaded.profile.values == Profile("x").values
    assert len(loaded.problems) == 1


def test_an_unreadable_profile_file_gives_the_defaults_and_a_problem(settings_folder_of_the_test: Path) -> None:
    profile_folder().mkdir(parents=True)
    file_of("Bytes").write_bytes(b"\xff\xfe\x00")
    loaded = load_profile("Bytes")
    assert loaded.profile.values == Profile("x").values and len(loaded.problems) == 1


def test_profiles_are_listed_renamed_and_deleted() -> None:
    for name in ("b", "A", "c"):
        save_profile(Profile(name))
    assert list_profiles() == ["A", "b", "c"]
    rename_profile("b", "B2")
    with pytest.raises(FileExistsError):
        rename_profile("A", "c")
    delete_profile("c")
    assert list_profiles() == ["A", "B2"]


@pytest.mark.parametrize(("name", "usable"), [("Mine", True), ("", False), (" x", False), ("x ", False), ("a/b", False), (".hidden", False), ("é 16:9", True)])
def test_a_profile_name_must_be_a_file_name_of_its_own(name: str, usable: bool) -> None:
    assert valid_name(name) == usable


def test_a_value_that_does_not_fit_cannot_be_set() -> None:
    with pytest.raises(ValueError):
        Profile("x").set("margin", "wide")


def test_settings_come_back_and_damaged_settings_give_defaults() -> None:
    settings = Settings(last_folder="/videos", parallel_videos=3)
    settings.program.set("existing_sheets", "skip")
    save_settings(settings)
    assert load_settings() == settings
    settings_file().write_text(json.dumps({"parallel_videos": "many", "program": {"existing_sheets": "skip", "name_taken": 5, "margin": 9},
                                           "last_folder": 5, "include_subfolders": False}))
    loaded = load_settings()
    assert (loaded.last_folder, loaded.include_subfolders) == ("", False)
    assert (loaded.parallel_videos, loaded.program.text("existing_sheets")) == (Settings().parallel_videos, "skip")
    assert "margin" not in loaded.program.values and len(loaded.problems) == 1  # a profile field is no program setting
    settings_file().write_text(json.dumps({"program": {"a_newer_setting": [1]}, "a_newer_entry": "x"}))
    save_settings(load_settings())
    stored = json.loads(settings_file().read_text())
    assert (stored["program"]["a_newer_setting"], stored["a_newer_entry"]) == ([1], "x")  # entries of a newer version are kept
    settings_file().write_text("{")
    assert load_settings() == Settings()


def test_a_profile_holds_no_program_setting_and_keeps_an_old_one_unread() -> None:
    # D-017: the Settings window belongs to the program
    assert not any(BY_KEY[key].program for key in Profile("x").values)
    with pytest.raises(KeyError):
        Profile("x").set("existing_sheets", "skip")
    loaded = profile_from_json("Old", json.dumps({"values": {"existing_sheets": "skip", "margin": 9}}))
    assert loaded.profile.unknown == {"existing_sheets": "skip"} and loaded.profile.values["margin"] == 9 and loaded.problems == []


@pytest.mark.parametrize("text", ['{"values": {"max_seconds_between_frames": 1' + "0" * 400 + '}}', '{"values": {"margin": 1' + "0" * 5000 + '}}'])
def test_numbers_too_long_to_use_never_crash(text: str) -> None:
    loaded = profile_from_json("Huge", text)
    assert loaded.profile.values == Profile("x").values and len(loaded.problems) == 1


@pytest.mark.parametrize("value", [2**31, -(2**31), 10**12])
def test_whole_numbers_beyond_what_qt_takes_fall_back(value: int) -> None:
    loaded = profile_from_json("Big", json.dumps({"values": {"time_font_size": value}}))
    assert loaded.profile.values["time_font_size"] == 14 and len(loaded.problems) == 1


def test_a_leftover_temporary_file_is_no_profile() -> None:
    save_profile(Profile("A"))
    (profile_folder() / ".saving-abc.json").write_text("{}")
    assert list_profiles() == ["A"]


def test_settings_with_a_number_too_long_give_defaults() -> None:
    settings_file().parent.mkdir(parents=True, exist_ok=True)
    settings_file().write_text('{"parallel_videos": 1' + "0" * 5000 + "}")
    assert load_settings() == Settings()


@pytest.mark.parametrize("stored", [[10, 20], [10, 20, 30, 40, True], [10, 20, -3, 40, 50], [10, 20, 30, 40, "50"], "wide"])
def test_damaged_column_widths_give_the_programs_own(stored: object) -> None:
    settings_file().parent.mkdir(parents=True, exist_ok=True)
    settings_file().write_text(json.dumps({"item_columns": stored}))
    assert load_settings().item_columns == []
    settings_file().write_text(json.dumps({"item_columns": [10, 20, 30, 40, 50]}))
    assert load_settings().item_columns == [10, 20, 30, 40, 50]



@pytest.mark.parametrize("stored", ["places", [1, 2], {"Effects": 5}, {"Effects": None}])
def test_a_damaged_window_place_is_simply_dropped(stored: object) -> None:
    # D-017 with OR-4: where a window stood is a convenience; a damaged entry never stops the program
    settings_file().parent.mkdir(parents=True, exist_ok=True)
    settings_file().write_text(json.dumps({"window_places": stored}))
    assert load_settings().window_places == {}


def test_the_places_of_the_windows_are_saved_and_come_back() -> None:
    # D-017: every window opens where it was left, also after the program was closed
    settings = Settings()
    settings.window_places["Effects"] = "AdnQywADAAAAAAEs"
    save_settings(settings)
    assert load_settings().window_places == {"Effects": "AdnQywADAAAAAAEs"}


def test_the_settings_folder_is_in_appdata_on_windows_and_the_old_one_moves_there_once(tmp_path: Path,
                                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    # D-012 (0.0.49): the usual place on Windows; the profiles made before stay, nothing is lost
    home = tmp_path / "home"
    old = home / ".config" / "chrono-thumbnails" / "profiles"
    old.mkdir(parents=True)
    (old / "Mine.json").write_text("{}")
    monkeypatch.delenv("XDG_CONFIG_HOME")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setattr(profile.Path, "home", lambda: home)
    assert profile.config_folder("linux") == home / ".config" / "chrono-thumbnails"
    assert profile.config_folder("win32") == tmp_path / "Roaming" / "chrono-thumbnails"
    assert (tmp_path / "Roaming" / "chrono-thumbnails" / "profiles" / "Mine.json").is_file() and not old.exists()
    assert profile.config_folder("win32") == tmp_path / "Roaming" / "chrono-thumbnails"  # once: the second time nothing moves


def test_an_old_windows_folder_that_cannot_be_moved_stays_in_use(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # OR-4: a folder that is locked or on another drive is used where it is, never left behind with the person's profiles
    home = tmp_path / "home"
    (home / ".config" / "chrono-thumbnails").mkdir(parents=True)
    monkeypatch.delenv("XDG_CONFIG_HOME")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setattr(profile.Path, "home", lambda: home)

    def refused(source: object, target: object) -> None:
        raise PermissionError("in use")

    monkeypatch.setattr(profile.os, "replace", refused)
    assert profile.config_folder("win32") == home / ".config" / "chrono-thumbnails"
