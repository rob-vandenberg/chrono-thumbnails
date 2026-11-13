from pathlib import Path

import pytest

from chrono_thumbnails.core.sheetname import (Naming, NamingRules, SheetNameError, base_folder, combined_base, first_number,
                                              frame_base, job_folder_names, name_problem, next_number, part_stamp, part_text,
                                              preserved_folders,
                                              run_folder_name, scheme_numbered, sheet_base, sheet_file_name, sheet_folder)

# --- Version ------------------------------------------------------------
__version__ = "test_sheetname.py 0.0.68"

# --- Version history ----------------------------------------------------
# v0.0.68: One Level Up is gone; Preserve folders structure (D-026 item 1)
# v0.0.65: The names of the reference program (D-026, D-027)
# v0.0.60: Initial: the folder and the name of a sheet (D-026)

VIDEO = Path("/videos/Holiday/clip.mp4")


def test_a_sheet_is_saved_next_to_its_video_under_its_full_name() -> None:
    # D-013 item 1: the video's extension stays, so clip.mkv never collides with clip.mp4
    rules = NamingRules()
    assert base_folder(VIDEO, rules) == VIDEO.parent
    assert sheet_file_name(sheet_base(VIDEO, rules), first_number(rules), rules) == "clip.mp4.jpg"
    rules = NamingRules(remove_extension=True, extension="png")
    assert sheet_file_name(sheet_base(Path("/v/clip.final.mp4"), rules), None, rules) == "clip.final.png"


def test_the_sheets_go_to_your_folder_or_next_to_the_video() -> None:
    # D-026 item 1 (0.0.68): Output folder, else next to the video; One Level Up and One Level Up Folder are gone
    assert base_folder(VIDEO, NamingRules()) == VIDEO.parent
    own = NamingRules(own_folder=str(Path("/out").resolve()))
    assert base_folder(VIDEO, own) == Path("/out").resolve()


def test_preserve_folders_structure_rebuilds_the_path_below_the_mount() -> None:
    # D-026 item 1 (0.0.68): the folders below the disk or share the video sits on, inside Your folder
    rules = NamingRules(own_folder=str(Path("/out").resolve()), preserve_folders=True)
    assert base_folder(VIDEO, rules, Path("/")) == Path("/out").resolve() / "videos/Holiday"
    share = Path("/run/share/Movies/Holiday/clip.mp4")
    assert base_folder(share, rules, Path("/run/share")) == Path("/out").resolve() / "Movies/Holiday"
    assert preserved_folders(share, Path("/run/share")) == Path("Movies/Holiday")
    assert preserved_folders(share, Path("/elsewhere")) == Path("run/share/Movies/Holiday")  # not below the mount: the whole path
    assert base_folder(VIDEO, NamingRules(preserve_folders=True)) == VIDEO.parent  # it needs Output folder


@pytest.mark.parametrize("rules", [NamingRules(own_folder=""), NamingRules(own_folder="relative/folder")])
def test_an_output_folder_that_cannot_be_used_fails_with_a_message(rules: NamingRules) -> None:
    # OR-4: a bad value fails only that video, with a message
    with pytest.raises(SheetNameError):
        base_folder(VIDEO, rules)


def test_the_folders_of_the_run_and_of_the_job() -> None:
    # D-026 items 2 and 3: the run's folder counts up, inside it the job's folder named after the sheet
    assert sheet_folder(VIDEO.parent, "Run_000001", "clip.mp4", windows=False) == VIDEO.parent / "Run_000001" / "clip.mp4"
    assert sheet_folder(VIDEO.parent, None, None, windows=False) == VIDEO.parent
    assert [run_folder_name(1), run_folder_name(12)] == ["Run_000001", "Run_000012"]
    assert name_problem(run_folder_name(1), windows=True) is None
    assert job_folder_names("clip.mp4") == ("clip.mp4", "clip", "clip.mp4_folder")


def test_the_naming_schemes_and_the_suffix() -> None:
    # D-026 item 4
    assert sheet_base(VIDEO, NamingRules(naming=Naming.FOLDER_NAME)) == "Holiday"
    assert sheet_base(VIDEO, NamingRules(naming=Naming.FOLDER_AND_FILE)) == "Holiday_clip.mp4"
    assert sheet_base(VIDEO, NamingRules(naming=Naming.FOLDER_AND_FILE, remove_extension=True, suffix="_sheet")) == "Holiday_clip_sheet"
    assert scheme_numbered("Holiday", 1) == "Holiday_0001" and scheme_numbered("Holiday", 23) == "Holiday_0023"
    top = Path(Path.cwd().anchor) / "clip.mp4"
    assert sheet_base(top, NamingRules(naming=Naming.FOLDER_NAME)) == "clip.mp4"  # a folder without a name: as Default


def test_numbers_and_parts() -> None:
    # D-026 items 5 and 6: a name is numbered only when it is taken, as in the reference program
    assert first_number(NamingRules()) is None and first_number(NamingRules(numbered=True)) is None
    assert [next_number(None), next_number(1), next_number(2)] == [1, 2, 3]
    assert sheet_file_name("clip.mp4", 2, NamingRules()) == "clip.mp4_(COPY_0002).jpg"
    assert [part_text(0), part_text(1), part_text(12)] == ["", "_multi.0001", "_multi.0012"]
    assert [part_stamp(0, 3), part_stamp(1, 3), part_stamp(12, 120)] == ["", "[001 / 003]", "[012 / 120]"]


def test_the_names_of_the_frame_files_and_of_the_combined_picture() -> None:
    # D-027: the frame files count from 0000 after the sheet; the combined picture is named after the folder
    assert frame_base("clip.mp4", 0) == "clip.mp4.0000"
    assert frame_base("clip.mp4_multi.0002", 11, 3725.6) == "clip.mp4_multi.0002.0011 - 01-02-05"
    assert combined_base("Holiday") == "_Holiday.all"
    assert combined_base("Holiday", 2) == "_Holiday.all_pack.0002"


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
