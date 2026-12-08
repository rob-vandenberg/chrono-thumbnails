import json
from pathlib import Path

import pytest

from chrono_thumbnails.config.profile import IMPORTED_NAME, Profile, ProfileFileError, export_profile, import_profile

# --- Version ------------------------------------------------------------
__version__ = "test_profilefiles.py 2.0.100"

# --- Version history ----------------------------------------------------
# v2.0.100: A message names the field by its new name (D-029)
# v0.0.61: Initial: Import and Export of profile files (D-027)


def test_an_exported_profile_imports_as_the_same_profile(tmp_path: Path) -> None:
    # D-027: Export writes the profile file of D-012; Import reads it back with every value and every unknown field
    profile = Profile("Wide")
    profile.set("sheet_max_width", 3840)
    profile.unknown["from_a_newer_version"] = [1, 2]
    path = tmp_path / "wide.json"
    export_profile(profile, path)
    loaded = import_profile(path.read_text(encoding="utf-8"), path.name)
    assert loaded.profile == profile and loaded.problems == []


def test_an_import_is_checked_as_a_loaded_profile() -> None:
    # D-012: a value of the wrong kind falls back to its default with a problem line; a missing field gets its default
    text = json.dumps({"format": 1, "name": "Odd", "values": {"sheet_max_width": "wide", "margin": 9}})
    loaded = import_profile(text, "odd.json")
    assert loaded.profile.name == "Odd" and loaded.profile.whole("margin") == 9
    assert loaded.profile.whole("sheet_max_width") == Profile("x").whole("sheet_max_width")
    assert loaded.problems == ["Odd: Largest sheet width had an unusable value; it is back at its default"]


@pytest.mark.parametrize(("stored", "file_name", "expected"), [(None, "From file.json", "From file"), ("", "From file.json", "From file"),
                                                                (".hidden", "x.json", "x"), ("a/b", "x.txt", "x.txt"),
                                                                (None, ".json", IMPORTED_NAME), (7, ".x.json", IMPORTED_NAME)])
def test_the_name_comes_from_the_file_when_the_profile_has_none_usable(stored: object, file_name: str, expected: str) -> None:
    text = json.dumps({"format": 1, "name": stored, "values": {}})
    assert import_profile(text, file_name).profile.name == expected


@pytest.mark.parametrize(("text", "reason"), [("not json {", "it is not a JSON file"), ("[1, 2]", "it holds no profile values"),
                                              ('{"name": "x"}', "it holds no profile values"),
                                              ('{"values": [1]}', "it holds no profile values"), ("[" * 100000, "it is not a JSON file")])
def test_a_file_that_is_no_profile_is_refused_with_a_message(text: str, reason: str) -> None:
    # OR-4: a file that is not a profile fails alone with a clear message, never a crash
    with pytest.raises(ProfileFileError, match=reason):
        import_profile(text, "bad.json")

