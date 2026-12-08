import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pytest

from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.sheetname import Naming, NamingRules, SheetNameError
from chrono_thumbnails.core.webaddress import WebAddress
from chrono_thumbnails.engine.sheetfiles import (check_writable, copy_date, existing_sheet, existing_sheets, job_folder_for,
                                                 make_folder, naming_rules, release_name, run_folder_for, sheet_place, take_name,
                                                 video_source)

# --- Version ------------------------------------------------------------
__version__ = "test_sheetfiles.py 2.0.100"

# --- Version history ----------------------------------------------------
# v2.0.100: The sheets that exist and a taken name are one choice each (D-029)
# v0.0.71: A BMP or TIFF sheet holds no video, so with Prevent collisions a picture that is there is never written over and the
#          sheet takes the next number (D-026 item 5)
# v0.0.68: Preserve folders structure instead of One Level Up (D-026 item 1)
# v0.0.65: The names of the reference program: a taken name is overwritten or gets "_(COPY_0001)", Skip looks only at the names,
#          the run's folder counts up and the job's folder is named after the sheet (D-026)
# v0.0.62: Skip counts only the sheets that hold this video as their source; a folder that cannot be written fails (D-026)
# v0.0.60: Initial: the naming rules from the settings, folders, free names, Skip and the date and time (D-026)

STARTED = datetime(2026, 11, 13, 14, 5, 9)


def test_the_naming_rules_come_from_the_settings() -> None:
    program = ProgramSettings()
    assert naming_rules(program, "linux") == NamingRules()  # every option off: next to the video, under its full name
    for key, value in (("own_folder_on", True), ("own_folder", "/out"), ("preserve_folders", True),
                       ("naming", "folder_and_file"), ("custom_suffix", "_x"), ("output_format", "png")):
        program.set(key, value)
    rules = naming_rules(program, "win32")
    assert (rules.own_folder, rules.preserve_folders, rules.naming, rules.suffix, rules.extension, rules.windows) == (
        "/out", True, Naming.FOLDER_AND_FILE, "", "png", True)  # the suffix counts only with its box on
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


def test_prevent_collisions_overwrites_the_sheet_of_this_video_and_keeps_another(tmp_path: Path) -> None:
    # D-026 item 5: the reference program overwrites a sheet of the same video, and numbers from _(COPY_0001) for another video
    rules = NamingRules(prevent_collisions=True)
    sources = {tmp_path / "clip.mp4.jpg": "/a/clip.mp4"}

    def read(path: Path) -> str:
        return sources.get(path, "")

    assert take_name(tmp_path, "clip.mp4", rules, "/a/clip.mp4", read) == (tmp_path / "clip.mp4.jpg", True)  # still free
    saved(tmp_path / "clip.mp4.jpg")
    assert take_name(tmp_path, "clip.mp4", rules, "/a/clip.mp4", read) == (tmp_path / "clip.mp4.jpg", False)  # the same video again
    saved(tmp_path / "clip.mp4.jpg")
    taken, made = take_name(tmp_path, "clip.mp4", rules, "/b/clip.mp4", read)
    assert (taken, made) == (tmp_path / "clip.mp4_(COPY_0001).jpg", True)  # another video of the same name
    sources[taken] = "/b/clip.mp4"
    saved(taken)
    assert take_name(tmp_path, "clip.mp4", rules, "/b/clip.mp4", read) == (taken, False)  # its own number again


def test_prevent_collisions_overwrites_a_sheet_that_holds_no_video(tmp_path: Path) -> None:
    # D-026 item 5: a picture without a source, such as one made before 0.0.62, is made again
    (tmp_path / "clip.mp4.jpg").write_text("old")
    assert take_name(tmp_path, "clip.mp4", NamingRules(prevent_collisions=True), "/a/clip.mp4", no_source) == (tmp_path / "clip.mp4.jpg", False)


def test_incremental_filenames_number_only_a_name_that_exists(tmp_path: Path) -> None:
    # D-026 item 5: the reference program keeps the plain name free of numbers and never overwrites
    rules = NamingRules(numbered=True)
    assert [take_name(tmp_path, "clip.mp4", rules)[0].name for _ in range(3)] == [
        "clip.mp4.jpg", "clip.mp4_(COPY_0001).jpg", "clip.mp4_(COPY_0002).jpg"]
    (tmp_path / "clip.mp4_(COPY_0003).jpg").mkdir()  # a folder of that name is taken too
    assert take_name(tmp_path, "clip.mp4", rules)[0].name == "clip.mp4_(COPY_0004).jpg"


def test_incremental_filenames_does_nothing_while_skip_is_on() -> None:
    # D-026 item 5: "Works only when Skip existing feature is disabled"
    program = ProgramSettings()
    program.set("name_taken", "number_always")
    assert naming_rules(program).numbered is True
    program.set("existing_sheets", "skip")
    assert naming_rules(program).numbered is False


def test_the_naming_scheme_based_on_the_folder_name_counts_per_sheet(tmp_path: Path) -> None:
    # D-026 item 4: "Holiday_0001", "Holiday_0002", the first free number in the folder
    rules = NamingRules(naming=Naming.FOLDER_NAME)
    assert [take_name(tmp_path, "Holiday", rules, scheme=True)[0].name for _ in range(3)] == [
        "Holiday_0001.jpg", "Holiday_0002.jpg", "Holiday_0003.jpg"]
    # a frame file and the combined picture are named after the sheet, so they never get a number of the scheme as well
    assert take_name(tmp_path, "Holiday_0001.0000", rules)[0].name == "Holiday_0001.0000.jpg"


def test_the_folder_of_a_run_counts_up_and_is_the_same_for_every_video(tmp_path: Path) -> None:
    # D-026 item 3: "Run_000001" and up, the first free number in that folder
    later = datetime(2026, 11, 13, 15, 0, 0)
    assert run_folder_for(tmp_path, STARTED) == "Run_000001"
    assert run_folder_for(tmp_path, STARTED) == "Run_000001"  # the same run, the same folder
    (tmp_path / "Run_000001").mkdir()
    assert run_folder_for(tmp_path, later) == "Run_000002"


def test_the_folder_of_a_job_dodges_a_file_of_that_name(tmp_path: Path) -> None:
    # D-026 item 2: "clip.mp4", else "clip", else "clip.mp4_folder"
    assert job_folder_for(tmp_path, "clip.mp4") == "clip.mp4"
    (tmp_path / "clip.mp4").write_text("the video itself")
    assert job_folder_for(tmp_path, "clip.mp4") == "clip"
    (tmp_path / "clip").write_text("x")
    assert job_folder_for(tmp_path, "clip.mp4") == "clip.mp4_folder"


def test_two_videos_at_the_same_time_never_get_the_same_name(tmp_path: Path) -> None:
    # D-026 item 5: with Prevent collisions, videos of the same name from different folders run at the same time; the empty file
    # that holds a name is no sheet, so the next video takes a number instead of writing over it
    rules = NamingRules(prevent_collisions=True)

    def one(number: int) -> Path:
        return take_name(tmp_path, "clip", rules, f"/videos/{number}/clip.mp4", no_source)[0]

    with ThreadPoolExecutor(8) as pool:
        names = list(pool.map(one, range(40)))
    assert len(set(names)) == 40


def test_skip_looks_only_at_the_names_of_the_sheets(tmp_path: Path) -> None:
    # D-026 item 8: Skip ... if ALL output files already EXIST; the reference program does not read what is in them
    video = tmp_path / "clip.mp4"
    rules = NamingRules(folder_per_job=True)
    place = sheet_place(video, rules, STARTED, (1, 2))
    assert place.folder == tmp_path / "clip.mp4" and place.bases == ("clip.mp4_multi.0001", "clip.mp4_multi.0002")
    assert existing_sheets(place, rules) is None
    make_folder(place.folder)
    (place.folder / "clip.mp4_multi.0001.jpg").write_text("x")
    assert existing_sheets(place, rules) is None
    (place.folder / "clip.mp4_multi.0002.jpg").write_text("of another video entirely")
    assert existing_sheets(place, rules) == [place.folder / "clip.mp4_multi.0001.jpg", place.folder / "clip.mp4_multi.0002.jpg"]


def no_source(_: Path) -> str:
    return ""


def saved(path: Path) -> None:
    """What the saving of a sheet does with its name: the picture is there and the name is free to look at again."""
    path.write_text("a sheet")
    release_name(path)


def test_a_name_another_video_is_saving_is_never_taken(tmp_path: Path) -> None:
    # D-026 item 5: while a video holds a name, from the empty file until its sheet is saved, no other video may take that name;
    # what is in the file is not read then, because it may be the other video's sheet of this very moment
    rules = NamingRules(prevent_collisions=True)
    first, _ = take_name(tmp_path, "clip.mp4", rules, "/a/clip.mp4", no_source)
    first.write_text("the sheet of /a/clip.mp4, just saved")
    second, _ = take_name(tmp_path, "clip.mp4", rules, "/b/clip.mp4", no_source)
    assert (first.name, second.name) == ("clip.mp4.jpg", "clip.mp4_(COPY_0001).jpg")


def test_an_empty_file_left_behind_by_a_killed_run_is_used_again(tmp_path: Path) -> None:
    # D-026 item 5: only the empty names this copy holds right now make another video take a number; a stale one is written over,
    # so the sheet gets its own name again and Skip finds it
    (tmp_path / "clip.mp4.jpg").touch()
    rules = NamingRules(prevent_collisions=True)
    # taken over and held by this video, so a save that fails removes it again
    assert take_name(tmp_path, "clip.mp4", rules, "/a/clip.mp4", no_source) == (tmp_path / "clip.mp4.jpg", True)


def test_two_videos_at_the_same_time_never_take_over_one_stale_file(tmp_path: Path) -> None:
    # D-026 item 5: of two videos of one name that find a file left behind by a killed run, one takes it over and the other
    # takes a number; they never both write the same sheet
    (tmp_path / "clip.mp4.jpg").touch()
    rules = NamingRules(prevent_collisions=True)

    def one(number: int) -> Path:
        return take_name(tmp_path, "clip.mp4", rules, f"/videos/{number}/clip.mp4", no_source)[0]

    with ThreadPoolExecutor(2) as pool:
        names = list(pool.map(one, range(2)))
    assert sorted(path.name for path in names) == ["clip.mp4.jpg", "clip.mp4_(COPY_0001).jpg"]


def test_a_name_two_videos_write_over_stays_held_until_both_are_done(tmp_path: Path) -> None:
    # D-026 item 5: with neither Prevent collisions nor Incremental filenames two videos of one name write the same file, the
    # last one winning; the name stays held until both are done, so neither frees it under the other
    rules = NamingRules()
    (tmp_path / "clip.mp4.jpg").write_text("an older sheet")
    first, _ = take_name(tmp_path, "clip.mp4", rules, "/a/clip.mp4", no_source)
    second, _ = take_name(tmp_path, "clip.mp4", rules, "/b/clip.mp4", no_source)
    assert first == second == tmp_path / "clip.mp4.jpg"
    release_name(first)
    with_collisions = NamingRules(prevent_collisions=True)
    assert take_name(tmp_path, "clip.mp4", with_collisions, "/c/clip.mp4", no_source)[0].name == "clip.mp4_(COPY_0001).jpg"
    release_name(second)


def test_a_save_that_fails_leaves_no_empty_file_and_keeps_another_sheet(tmp_path: Path) -> None:
    # D-026 item 5: the file that held a name goes when the save fails, but only while it is still empty: with neither option on
    # another video may have saved its own sheet under that name in the meantime
    rules = NamingRules()
    alone, reserved = take_name(tmp_path, "alone.mp4", rules, "/a/alone.mp4", no_source)
    release_name(alone, remove_empty=reserved)  # the save failed
    assert not alone.exists()
    first, reserved_first = take_name(tmp_path, "clip.mp4", rules, "/a/clip.mp4", no_source)
    second, reserved_second = take_name(tmp_path, "clip.mp4", rules, "/b/clip.mp4", no_source)
    assert (reserved_first, reserved_second) == (True, False) and first == second
    second.write_text("the sheet of /b/clip.mp4")  # the second video saves first
    release_name(second)
    release_name(first, remove_empty=reserved_first)  # the first video fails
    assert first.read_text() == "the sheet of /b/clip.mp4"  # the sheet that was saved is still there


def test_a_format_that_cannot_hold_the_video_never_writes_over_a_picture(tmp_path: Path) -> None:
    # D-026 item 5 (0.0.71): a BMP or TIFF sheet holds no video, so with Prevent collisions the name is all there is: a picture
    # that is already there is kept and the sheet takes the next number, run after run
    bmp = NamingRules(prevent_collisions=True, extension="bmp", source_kept=False)
    first, _ = take_name(tmp_path, "clip.mp4", bmp, "/a/clip.mp4", no_source)
    assert first.name == "clip.mp4.bmp"
    saved(first)
    second, _ = take_name(tmp_path, "clip.mp4", bmp, "/b/clip.mp4", no_source)
    assert second.name == "clip.mp4_(COPY_0001).bmp"  # another video of the same name
    saved(second)
    again, _ = take_name(tmp_path, "clip.mp4", bmp, "/a/clip.mp4", no_source)
    assert again.name == "clip.mp4_(COPY_0002).bmp"  # the same video again: its own sheet is kept too, the next number is taken
    release_name(again)
    (tmp_path / "other.mp4.jpg").write_text("a sheet of some video")
    jpg = NamingRules(prevent_collisions=True)
    stayed, _ = take_name(tmp_path, "other.mp4", jpg, "/a/other.mp4", no_source)
    assert stayed.name == "other.mp4.jpg"  # JPG holds the video: the picture that holds none is written over
    release_name(stayed)


def test_a_format_that_cannot_hold_the_video_is_written_over_without_prevent_collisions(tmp_path: Path) -> None:
    # D-026 item 5 (0.0.71): with Prevent collisions off a BMP sheet is written over, as every other format is
    bmp = NamingRules(extension="bmp", source_kept=False)
    (tmp_path / "clip.mp4.bmp").write_text("a sheet of some video")
    path, made = take_name(tmp_path, "clip.mp4", bmp, "/a/clip.mp4", no_source)
    assert (path.name, made) == ("clip.mp4.bmp", False)
    release_name(path)


def test_the_naming_rules_know_which_formats_hold_the_video() -> None:
    program = ProgramSettings()
    assert naming_rules(program).source_kept is True  # JPG
    program.set("output_format", "tiff")
    assert naming_rules(program).source_kept is False
    program.set("output_format", "png")
    assert naming_rules(program).source_kept is True


def test_an_empty_file_left_behind_is_no_sheet_for_skip(tmp_path: Path) -> None:
    # D-026 items 5 and 8: a run that is killed can leave the empty file that held a name; Skip must not take it for a sheet
    rules = NamingRules()
    (tmp_path / "clip.mp4.jpg").touch()
    assert existing_sheet(tmp_path, "clip.mp4", rules) is None
    (tmp_path / "clip.mp4.jpg").write_text("a sheet")
    assert existing_sheet(tmp_path, "clip.mp4", rules) == tmp_path / "clip.mp4.jpg"


def test_skip_never_skips_with_the_folder_name_scheme(tmp_path: Path) -> None:
    # D-026 item 8: the number of "Holiday_0001" is only known while saving, so the name to look for is not known beforehand
    rules = NamingRules(naming=Naming.FOLDER_NAME)
    place = sheet_place(tmp_path / "clip.mp4", rules, STARTED)
    (tmp_path / "chrono-thumbnails.jpg").write_text("x")
    assert existing_sheet(tmp_path, place.bases[0], rules) is None
    assert existing_sheets(place, rules) is None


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
