from datetime import datetime
from pathlib import Path

import pytest

from chrono_thumbnails.core.sheetname import (Naming, NamingRules, SheetNameError, first_number, name_problem, next_number, part_text,
                                              run_folder_name, sheet_base, sheet_file_name, sheet_folder)

# --- Version ------------------------------------------------------------
__version__ = "test_sheetname.py 0.0.60"

# --- Version history ----------------------------------------------------
# v0.0.60: Initial: the folder and the name of a sheet (D-026)

VIDEO = Path("/videos/Holiday/clip.mp4")
STARTED = datetime(2026, 11, 13, 14, 5, 9)


def test_a_sheet_is_saved_next_to_its_video_under_its_full_name() -> None:
    # D-013 item 1: the video's extension stays, so clip.mkv never collides with clip.mp4
    rules = NamingRules()
    assert sheet_folder(VIDEO, rules, STARTED) == VIDEO.parent
    assert sheet_file_name(sheet_base(VIDEO, rules), first_number(rules), rules) == "clip.mp4.jpg"
    rules = NamingRules(remove_extension=True, extension="png")
    assert sheet_file_name(sheet_base(Path("/v/clip.final.mp4"), rules), None, rules) == "clip.final.png"


def test_the_output_folder_choices_and_which_one_wins() -> None:
    # D-026 item 1: Output folder, then One Level Up Folder, then One Level Up, else next to the video
    assert sheet_folder(VIDEO, NamingRules(one_level_up=True), STARTED) == Path("/videos")
    assert sheet_folder(VIDEO, NamingRules(one_level_up=True, one_level_up_folder="Sheets"), STARTED) == Path("/videos/Sheets")
    own = NamingRules(own_folder=str(Path("/out").resolve()), one_level_up=True, one_level_up_folder="Sheets")
    assert sheet_folder(VIDEO, own, STARTED) == Path("/out").resolve()


@pytest.mark.parametrize("rules", [NamingRules(own_folder=""), NamingRules(own_folder="relative/folder"),
                                   NamingRules(one_level_up_folder=""), NamingRules(one_level_up_folder="a/b"),
                                   NamingRules(one_level_up_folder="Sheets.", windows=True)])
def test_an_output_folder_that_cannot_be_used_fails_with_a_message(rules: NamingRules) -> None:
    # OR-4: a bad value fails only that video, with a message
    with pytest.raises(SheetNameError):
        sheet_folder(VIDEO, rules, STARTED)


def test_a_video_at_the_top_has_no_folder_one_level_up() -> None:
    top = Path(Path.cwd().anchor) / "clip.mp4"
    with pytest.raises(SheetNameError, match="one level up"):
        sheet_folder(top, NamingRules(one_level_up=True), STARTED)


def test_the_folders_of_the_run_and_of_the_job() -> None:
    # D-026 items 2 and 3: the run's folder by its start, inside it the job's folder named after the video
    rules = NamingRules(folder_per_run=True, folder_per_job=True)
    assert sheet_folder(VIDEO, rules, STARTED) == VIDEO.parent / "2026-11-13 14-05-09" / "clip"
    assert run_folder_name(STARTED) == "2026-11-13 14-05-09" and name_problem(run_folder_name(STARTED), windows=True) is None


def test_the_naming_schemes_and_the_suffix() -> None:
    # D-026 item 4
    assert sheet_base(VIDEO, NamingRules(naming=Naming.FOLDER_NAME)) == "Holiday"
    assert sheet_base(VIDEO, NamingRules(naming=Naming.FOLDER_AND_FILE)) == "Holiday - clip.mp4"
    assert sheet_base(VIDEO, NamingRules(naming=Naming.FOLDER_AND_FILE, remove_extension=True, suffix="_sheet")) == "Holiday - clip_sheet"
    top = Path(Path.cwd().anchor) / "clip.mp4"
    assert sheet_base(top, NamingRules(naming=Naming.FOLDER_NAME)) == "clip.mp4"  # a folder without a name: as Default


def test_numbers_and_parts() -> None:
    # D-026 items 5 and 6
    assert first_number(NamingRules()) is None and first_number(NamingRules(numbered=True)) == 1
    assert [next_number(None), next_number(1), next_number(2)] == [2, 2, 3]
    assert sheet_file_name("clip.mp4", 2, NamingRules()) == "clip.mp4 (2).jpg"
    assert [part_text(0, 12), part_text(1, 12), part_text(12, 12), part_text(3, 3)] == ["", " - 01", " - 12", " - 3"]


@pytest.mark.parametrize(("name", "windows", "allowed"), [
    ("clip.jpg", True, True), ("a:b.jpg", False, True), ("a:b.jpg", True, False), ("a?.jpg", True, False), ("clip.", True, False),
    ("clip ", True, False), ("CON.jpg", True, False), ("con", True, False), ("lpt1.txt", True, False), ("CONSOLE.jpg", True, True),
    ("a/b", False, False), ("", False, False), ("..", False, False), ("tab\there", True, False)])
def test_the_names_the_systems_do_not_allow(name: str, windows: bool, allowed: bool) -> None:
    # D-026 item 7: a name works on Linux and on Windows, or the video fails with a message
    assert (name_problem(name, windows) is None) == allowed


def test_a_suffix_windows_does_not_allow_fails_with_a_message() -> None:
    rules = NamingRules(suffix="a|b", windows=True)
    with pytest.raises(SheetNameError, match="not allow"):
        sheet_file_name(sheet_base(VIDEO, rules), None, rules)
