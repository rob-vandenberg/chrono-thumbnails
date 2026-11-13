import math
import os
import threading
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtGui import QImage
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import BY_KEY
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.timeline import places_needed
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.ui.sheetjob import make_sheet, plan_sheets, timeline_rules
from tests.conftest import VideoSamples

# --- Version ------------------------------------------------------------
__version__ = "test_ui_sheetfiles.py 0.0.60"

# --- Version history ----------------------------------------------------
# v0.0.60: Initial: the place and name of the sheets, Skip, the date and time, Multi-Files with the Main Screenlist (D-026)

STARTED = datetime(2026, 11, 13, 14, 5, 9)
OPTIONS = ("own_folder_on", "own_folder", "one_level_up", "one_level_up_folder_on", "named_folder", "naming", "prevent_collisions",
           "custom_suffix_on", "custom_suffix", "keep_original_date", "multi_files_on", "numbered_names", "folder_per_job",
           "folder_per_run", "main_screenlist")


def fast_profile(**values: bool | int | float | str) -> Profile:
    profile = Profile("fast")
    for key, value in {"sheet_max_width": 400, "sheet_max_height": 300, "fewest_rows_square": 1, "cut_start_on": False,
                       "cut_end_on": False, **values}.items():
        profile.set(key, value)
    return profile


def stepped_profile(**values: bool | int | float | str) -> Profile:
    """A Simple matrix of 2 tiles with a frame every 0.5 s of the 3-second video: more steps than one sheet holds."""
    return fast_profile(**{"grid_mode": "simple", "simple_columns": 2, "simple_rows": 1, "simple_tile_width": 32, "specific_step_on": True,
                           "specific_step_seconds": 0.5, **values})


def program(**values: bool | str) -> ProgramSettings:
    settings = ProgramSettings()
    for key, value in values.items():
        settings.set(key, value)
    return settings


def video_in(tmp_path: Path, test_videos: VideoSamples, folder: str = "videos/Holiday", name: str = "clip.mp4") -> Path:
    video = tmp_path / folder / name
    video.parent.mkdir(parents=True, exist_ok=True)
    video.write_bytes(test_videos.plain.read_bytes())
    return video


def test_every_place_and_name_option_takes_effect_now() -> None:
    # D-026: none of them is greyed out as a later option any more
    for key in OPTIONS:
        assert BY_KEY[key].takes_effect, key


def test_the_original_date_and_time_is_on_by_default(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 9: the owner's choice
    video = video_in(tmp_path, test_videos)
    os.utime(video, ns=(1_600_000_000_000_000_000, 1_500_000_000_000_000_000))
    result = make_sheet(video, fast_profile(), ProgramSettings(), threading.Event())
    assert result.output.stat().st_mtime_ns == 1_500_000_000_000_000_000
    later = make_sheet(video, fast_profile(), program(keep_original_date=False), threading.Event())
    assert later.output.stat().st_mtime_ns != 1_500_000_000_000_000_000


def test_the_output_folders_are_made_where_the_settings_say(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 items 1 to 3
    video = video_in(tmp_path, test_videos)
    own = tmp_path / "out" / "deeper"
    result = make_sheet(video, fast_profile(), program(own_folder_on=True, own_folder=str(own)), threading.Event())
    assert result.output == own / "clip.mp4.jpg" and not QImage(str(result.output)).isNull()
    result = make_sheet(video, fast_profile(), program(one_level_up=True), threading.Event())
    assert result.output == tmp_path / "videos" / "clip.mp4.jpg"
    result = make_sheet(video, fast_profile(), program(one_level_up_folder_on=True, named_folder="Sheets", folder_per_run=True,
                                                       folder_per_job=True), threading.Event(), run_started=STARTED)
    assert result.output == tmp_path / "videos" / "Sheets" / "2026-11-13 14-05-09" / "clip" / "clip.mp4.jpg"
    assert sorted(path.name for path in video.parent.iterdir()) == ["clip.mp4"]  # nothing next to the video, no temporary file


def test_the_name_options_and_collisions(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 items 4 and 5
    video = video_in(tmp_path, test_videos)
    settings = program(naming="folder_and_file", remove_video_extension=True, custom_suffix_on=True, custom_suffix="_sheet",
                       prevent_collisions=True)
    names = [make_sheet(video, fast_profile(), settings, threading.Event()).output.name for _ in range(2)]
    assert names == ["Holiday - clip_sheet.jpg", "Holiday - clip_sheet (2).jpg"]
    numbered = program(naming="folder_name", numbered_names=True)
    assert make_sheet(video, fast_profile(), numbered, threading.Event()).output.name == "Holiday (1).jpg"


def test_skip_works_with_the_place_and_name_options(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 8
    video = video_in(tmp_path, test_videos)
    settings = program(one_level_up_folder_on=True, named_folder="Sheets", numbered_names=True, skip_existing=True)
    first = make_sheet(video, fast_profile(), settings, threading.Event())
    assert (first.output.name, first.skipped) == ("clip.mp4 (1).jpg", False)
    again = make_sheet(video, fast_profile(), settings, threading.Event())
    assert (again.output, again.skipped) == (first.output, True)


def test_a_place_that_cannot_be_used_fails_only_that_video(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # OR-4: a folder that cannot be made, a name the system does not allow
    video = video_in(tmp_path, test_videos)
    (tmp_path / "file").write_text("x")
    with pytest.raises(OSError, match="could not be made"):
        make_sheet(video, fast_profile(), program(own_folder_on=True, own_folder=str(tmp_path / "file" / "sub")), threading.Event())
    with pytest.raises(ValueError, match="Your folder"):
        make_sheet(video, fast_profile(), program(own_folder_on=True), threading.Event())
    with pytest.raises(ValueError, match="slash"):
        make_sheet(video, fast_profile(), program(custom_suffix_on=True, custom_suffix="a/b"), threading.Event())


def steps_of(video: Path, profile: Profile) -> int:
    info = probe_video(video)
    return places_needed(info.duration_seconds, info.frame_seconds, timeline_rules(profile))


def test_multi_files_give_a_numbered_sheet_per_so_many_steps(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 6: every step gets a place, on as many sheets of the profile's grid as needed
    video = video_in(tmp_path, test_videos)
    profile = stepped_profile()
    parts = math.ceil(steps_of(video, profile) / 2)
    assert parts >= 3
    plan = plan_sheets(video, profile, multi_files=True)
    assert plan.parts == tuple(range(1, parts + 1)) and all(len(sheet.layout.places()) == 2 for sheet in plan.sheets)
    assert [position for sheet in plan.sheets for position in sheet.positions] == sorted({position for sheet in plan.sheets
                                                                                          for position in sheet.positions})
    result = make_sheet(video, profile, program(multi_files_on=True), threading.Event())
    assert [path.name for path in result.outputs] == [f"clip.mp4 - {part}.jpg" for part in range(1, parts + 1)]
    assert all(not QImage(str(path)).isNull() for path in result.outputs)
    assert make_sheet(video, profile, program(multi_files_on=True, skip_existing=True), threading.Event()).skipped


def test_the_main_screenlist_comes_first_and_multi_files_off_gives_one_sheet(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    video = video_in(tmp_path, test_videos)
    result = make_sheet(video, stepped_profile(main_screenlist=True), program(multi_files_on=True), threading.Event())
    assert result.outputs[0].name == "clip.mp4.jpg" and result.outputs[1].name == "clip.mp4 - 1.jpg"
    assert plan_sheets(video, stepped_profile(main_screenlist=True)).parts == (0,)  # without Multi-Files: one sheet, as before
    assert plan_sheets(video, stepped_profile(specific_step_seconds=10.0), multi_files=True).parts == (0,)  # the steps fit one sheet
    extended = plan_sheets(video, stepped_profile(main_screenlist=True, specific_step_extend=True), multi_files=True)
    assert len(extended.sheets[0].layout.places()) > 2 and len(extended.sheets[1].layout.places()) == 2  # the main sheet grows
