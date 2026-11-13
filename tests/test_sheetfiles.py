import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pytest

from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.sheetname import Naming, NamingRules, SheetNameError
from chrono_thumbnails.core.webaddress import WebAddress
from chrono_thumbnails.engine.sheetfiles import (check_writable, copy_date, existing_sheet, existing_sheets, make_folder, naming_rules,
                                                 sheet_place, take_name, video_source)

# --- Version ------------------------------------------------------------
__version__ = "test_sheetfiles.py 0.0.62"

# --- Version history ----------------------------------------------------
# v0.0.62: Skip counts only the sheets that hold this video as their source; a folder that cannot be written fails (D-026)
# v0.0.60: Initial: the naming rules from the settings, folders, free names, Skip and the date and time (D-026)

STARTED = datetime(2026, 11, 13, 14, 5, 9)


def test_the_naming_rules_come_from_the_settings() -> None:
    program = ProgramSettings()
    assert naming_rules(program, "linux") == NamingRules()  # every option off: next to the video, under its full name
    for key, value in (("own_folder_on", True), ("own_folder", "/out"), ("one_level_up_folder_on", True), ("named_folder", "Sheets"),
                       ("naming", "folder_and_file"), ("custom_suffix", "_x"), ("output_format", "png")):
        program.set(key, value)
    rules = naming_rules(program, "win32")
    assert (rules.own_folder, rules.one_level_up_folder, rules.naming, rules.suffix, rules.extension, rules.windows) == (
        "/out", "Sheets", Naming.FOLDER_AND_FILE, "", "png", True)  # the suffix counts only with its box on
    program.set("custom_suffix_on", True)
    assert naming_rules(program).suffix == "_x"


def test_missing_folders_are_made_and_a_folder_that_cannot_be_made_fails_with_a_message(tmp_path: Path) -> None:
    # D-026 item 1, OR-4
    make_folder(tmp_path / "a" / "b")
    assert (tmp_path / "a" / "b").is_dir()
    (tmp_path / "file").write_text("x")
    with pytest.raises(OSError, match="could not be made"):
        make_folder(tmp_path / "file" / "sub")


def test_without_numbers_a_sheet_takes_its_own_name(tmp_path: Path) -> None:
    (tmp_path / "clip.mp4.jpg").write_text("old")
    assert take_name(tmp_path, "clip.mp4", NamingRules()) == (tmp_path / "clip.mp4.jpg", False)  # overwritten, as before


def test_prevent_collisions_never_overwrites_another_file(tmp_path: Path) -> None:
    # D-026 item 5: the first free number, from 2
    rules = NamingRules(prevent_collisions=True)
    assert take_name(tmp_path, "clip.mp4", rules) == (tmp_path / "clip.mp4.jpg", True)
    assert take_name(tmp_path, "clip.mp4", rules) == (tmp_path / "clip.mp4 (2).jpg", True)
    (tmp_path / "clip.mp4 (3).jpg").mkdir()  # a folder of that name is taken too
    assert take_name(tmp_path, "clip.mp4", rules) == (tmp_path / "clip.mp4 (4).jpg", True)


def test_incremental_filenames_always_number(tmp_path: Path) -> None:
    rules = NamingRules(numbered=True)
    assert [take_name(tmp_path, "clip.mp4", rules)[0].name for _ in range(3)] == ["clip.mp4 (1).jpg", "clip.mp4 (2).jpg", "clip.mp4 (3).jpg"]


def test_two_videos_at_the_same_time_never_get_the_same_name(tmp_path: Path) -> None:
    rules = NamingRules(prevent_collisions=True)

    def one(_: int) -> Path:
        return take_name(tmp_path, "clip", rules)[0]

    with ThreadPoolExecutor(8) as pool:
        names = list(pool.map(one, range(40)))
    assert len(set(names)) == 40


def test_skip_looks_for_the_first_name_of_every_sheet(tmp_path: Path) -> None:
    # D-026 item 8: Skip ... if ALL output files already EXIST, for every option
    video = tmp_path / "clip.mp4"
    rules = NamingRules(numbered=True, folder_per_job=True)
    place = sheet_place(video, rules, STARTED, (1, 2))
    assert place.folder == tmp_path / "clip" and place.bases == ("clip.mp4 - 1", "clip.mp4 - 2")
    assert existing_sheets(place, rules, "clip", no_source) is None
    make_folder(place.folder)
    (place.folder / "clip.mp4 - 1 (1).jpg").write_text("x")
    assert existing_sheets(place, rules, "clip", no_source) is None
    (place.folder / "clip.mp4 - 2 (1).jpg").write_text("x")
    assert existing_sheets(place, rules, "clip", no_source) == [place.folder / "clip.mp4 - 1 (1).jpg", place.folder / "clip.mp4 - 2 (1).jpg"]


def no_source(_: Path) -> str:
    return ""


def test_skip_counts_only_a_sheet_of_this_video(tmp_path: Path) -> None:
    # D-026 item 8: /a/clip.mp4 and /b/clip.mp4 in one Output folder; each counts only its own sheet, at the first name or a later number
    sources = {tmp_path / "clip.mp4.jpg": "/a/clip.mp4", tmp_path / "clip.mp4 (2).jpg": "/b/clip.mp4"}
    for path in sources:
        path.write_text("x")

    def read(path: Path) -> str:
        return sources.get(path, "")

    rules = NamingRules(prevent_collisions=True)
    assert existing_sheet(tmp_path, "clip.mp4", rules, "/a/clip.mp4", read) == tmp_path / "clip.mp4.jpg"
    assert existing_sheet(tmp_path, "clip.mp4", rules, "/b/clip.mp4", read) == tmp_path / "clip.mp4 (2).jpg"
    assert existing_sheet(tmp_path, "clip.mp4", rules, "/c/clip.mp4", read) is None  # stops at the first missing name, (3)
    assert existing_sheet(tmp_path, "clip.mp4", NamingRules(), "/b/clip.mp4", read) is None  # without numbers only the plain name


def test_a_sheet_without_a_source_counts_only_at_its_first_name(tmp_path: Path) -> None:
    # D-026 item 8: a sheet made before 0.0.62 holds no source
    rules = NamingRules(prevent_collisions=True)
    (tmp_path / "clip.mp4.jpg").write_text("x")
    assert existing_sheet(tmp_path, "clip.mp4", rules, "/a/clip.mp4", no_source) == tmp_path / "clip.mp4.jpg"

    def other_first(path: Path) -> str:
        return "/b/clip.mp4" if path.name == "clip.mp4.jpg" else ""

    (tmp_path / "clip.mp4 (2).jpg").write_text("x")
    assert existing_sheet(tmp_path, "clip.mp4", rules, "/a/clip.mp4", other_first) is None  # never at a numbered name


def test_the_source_is_the_full_path_or_the_web_address(tmp_path: Path) -> None:
    assert video_source(tmp_path / "clip.mp4") == os.path.abspath(tmp_path / "clip.mp4")
    assert video_source(WebAddress("https://example.com/a/clip.mp4")) == "https://example.com/a/clip.mp4"


def cannot_lock_a_folder() -> bool:
    """A folder is made read-only by its mode on Linux only, and root writes in it all the same."""
    if sys.platform != "win32":
        return os.geteuid() == 0
    return True


@pytest.mark.skipif(cannot_lock_a_folder(), reason="no read-only folder on this system for this user")
def test_a_folder_that_cannot_be_written_fails_with_a_message(tmp_path: Path) -> None:
    # D-026 item 7, OR-4
    check_writable(tmp_path)
    assert list(tmp_path.iterdir()) == []  # the check leaves nothing behind
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o555)
    try:
        with pytest.raises(OSError, match="could not be saved"):
            check_writable(locked)
    finally:
        locked.chmod(0o755)


def test_a_name_that_is_not_allowed_fails_before_any_frame(tmp_path: Path) -> None:
    with pytest.raises(SheetNameError):
        sheet_place(tmp_path / "clip.mp4", NamingRules(suffix="/x"), STARTED)


def test_the_sheet_gets_the_date_and_time_of_its_video(tmp_path: Path) -> None:
    # D-026 item 9: the video's last change, on Linux and Windows
    video, sheet = tmp_path / "clip.mp4", tmp_path / "clip.mp4.jpg"
    video.write_text("v")
    sheet.write_text("s")
    os.utime(video, ns=(1_600_000_000_000_000_000, 1_500_000_000_000_000_000))
    copy_date(video, sheet)
    assert sheet.stat().st_mtime_ns == 1_500_000_000_000_000_000
    with pytest.raises(OSError, match="date and time"):
        copy_date(tmp_path / "gone.mp4", sheet)
