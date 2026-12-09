import gc
import math
import os
import time
import threading
import weakref
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtGui import QImage
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import BY_KEY
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.sheetname import part_stamp
from chrono_thumbnails.core.timeline import places_needed
from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.engine.grab import Frame
from chrono_thumbnails.engine.jobs import Cancelled
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.engine.sheetfiles import mount_of
from chrono_thumbnails.ui import sheetjob
from chrono_thumbnails.ui.sheet import draw_sheet, stamp_band
from chrono_thumbnails.engine.jobs import RunSignal
from chrono_thumbnails.engine.sheetrules import timeline_rules
from chrono_thumbnails.ui.sheetjob import SheetClock, make_sheet, plan_sheets, read_source, sheet_timeout_seconds
from tests.conftest import VideoSamples
from tests.test_sheetfiles import cannot_lock_a_folder

# --- Version ------------------------------------------------------------
__version__ = "test_ui_sheetfiles.py 3.0.133"

# --- Version history ----------------------------------------------------
# v3.0.133: Tests run in Dutch too; a test of the US English words is marked english_words (D-034)
# v3.0.132: timeline_rules comes from engine/sheetrules.py (D-034)
# v2.0.100: Multi-Files and what does not fit the grid are one choice of the profile; the plan reads it from there (D-029)
# v0.0.68: Preserve folders structure instead of One Level Up (D-026 item 1)
# v0.0.65: The names and folders of the reference program, Multi-Files with Extend Matrix and its stamp (D-026)
# v0.0.63: A video cancelled at a later part of Multi-Files, or whose date cannot be set, keeps none of its sheets (D-026)
# v0.0.62: Skip with two videos of one name in one folder; a folder that cannot be written fails before the first frame; each part
#          of Multi-Files is saved before the next is drawn (D-026)
# v0.0.60: Initial: the place and name of the sheets, Skip, the date and time, Multi-Files with the Main Screenlist (D-026)

STARTED = datetime(2026, 11, 13, 14, 5, 9)
OPTIONS = ("own_folder_on", "own_folder", "preserve_folders", "delete_orphans", "naming", "name_taken",
           "custom_suffix_on", "custom_suffix", "keep_original_date", "overflow", "existing_sheets", "folder_per_job",
           "folder_per_run")


def fast_profile(**values: bool | int | float | str) -> Profile:
    profile = Profile("fast")
    for key, value in {"sheet_max_width": 400, "sheet_max_height": 300, "fewest_rows_square": 1, "cut_start_on": False,
                       "cut_end_on": False, **values}.items():
        profile.set(key, value)
    return profile


def stepped_profile(**values: bool | int | float | str) -> Profile:
    """A Simple matrix of 2 tiles with a frame every 0.5 s of the 3-second video: more steps than one sheet holds."""
    return fast_profile(**{"grid_mode": "simple", "simple_columns": 2, "simple_rows": 1, "simple_tile_width": 32, "specific_step_on": True,
                           "specific_step_seconds": 0.5, "overflow": "grow", **values})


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
    result = make_sheet(video, fast_profile(), program(own_folder_on=True, own_folder=str(own), preserve_folders=True), threading.Event())
    inside = video.parent.relative_to(mount_of(video))  # the video's own folders below its disk or share (D-026 item 1)
    assert result.output == own / inside / "clip.mp4.jpg"
    result = make_sheet(video, fast_profile(), program(own_folder_on=True, own_folder=str(own), folder_per_run=True,
                                                       folder_per_job=True), threading.Event(), run_started=STARTED)
    assert result.output == own / "Run_000001" / "clip.mp4" / "clip.mp4.jpg"
    assert sorted(path.name for path in video.parent.iterdir()) == ["clip.mp4"]  # nothing next to the video, no temporary file


def test_the_name_options_and_collisions(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 items 4 and 5
    video = video_in(tmp_path, test_videos)
    settings = program(naming="folder_and_file", remove_video_extension=True, custom_suffix_on=True, custom_suffix="_sheet",
                       name_taken="number_other")
    names = [make_sheet(video, fast_profile(), settings, threading.Event()).output.name for _ in range(2)]
    assert names == ["Holiday_clip_sheet.jpg", "Holiday_clip_sheet.jpg"]  # the same video again: its own sheet is made again
    numbered = program(naming="folder_name", name_taken="number_always")
    assert make_sheet(video, fast_profile(), numbered, threading.Event()).output.name == "Holiday_0001.jpg"


def test_skip_works_with_the_place_and_name_options(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 8
    video = video_in(tmp_path, test_videos)
    settings = program(own_folder_on=True, own_folder=str(tmp_path / "out"), name_taken="number_always", existing_sheets="skip")
    first = make_sheet(video, fast_profile(), settings, threading.Event())
    assert (first.output.name, first.skipped) == ("clip.mp4.jpg", False)
    again = make_sheet(video, fast_profile(), settings, threading.Event())
    assert (again.output, again.skipped) == (first.output, True)


@pytest.mark.english_words
def test_the_longest_time_for_one_sheet_stops_a_video_with_a_message(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017 (0.0.68): a video whose sheet takes longer is stopped; the run goes on with the next one
    video = video_in(tmp_path, test_videos)
    settings = program(sheet_timeout="15")
    assert sheet_timeout_seconds(settings) == 15.0 and sheet_timeout_seconds(ProgramSettings()) == 180.0
    original = sheetjob.grab_frame

    def crawl(path: Video, stream_index: int, position: float, width: int, height: int, odd: float | None = None,
              cancelled: threading.Event | None = None) -> Frame:
        if cancelled is not None:
            cancelled.wait(0.5)  # the time runs out while this frame is taken
        return original(path, stream_index, position, width, height, odd, cancelled)

    monkeypatch.setattr(sheetjob, "grab_frame", crawl)
    monkeypatch.setattr(sheetjob, "sheet_timeout_seconds", lambda settings: 0.05)  # pyrefly: ignore[implicit-any-lambda]
    with pytest.raises(ValueError, match="Longest time for one sheet"):
        make_sheet(video, fast_profile(), settings, threading.Event())
    monkeypatch.undo()
    assert not list(video.parent.glob("*.jpg"))  # a video that is stopped keeps no half sheet
    assert make_sheet(video, fast_profile(), settings, threading.Event()).output.name == "clip.mp4.jpg"  # 15 seconds is plenty


@pytest.mark.english_words
def test_a_place_that_cannot_be_used_fails_only_that_video(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # OR-4: a folder that cannot be made, a name the system does not allow
    video = video_in(tmp_path, test_videos)
    (tmp_path / "file").write_text("x")
    with pytest.raises(OSError, match="could not be made"):
        make_sheet(video, fast_profile(), program(own_folder_on=True, own_folder=str(tmp_path / "file" / "sub")), threading.Event())
    with pytest.raises(ValueError, match="The folder for the sheets"):
        make_sheet(video, fast_profile(), program(own_folder_on=True), threading.Event())
    with pytest.raises(ValueError, match="slash"):
        make_sheet(video, fast_profile(), program(custom_suffix_on=True, custom_suffix="a/b"), threading.Event())


def steps_of(video: Path, profile: Profile) -> int:
    info = probe_video(video)
    return places_needed(info.duration_seconds, info.frame_seconds, timeline_rules(profile))


def test_multi_files_give_a_numbered_sheet_per_so_many_steps(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 6: every step gets a place, on as many sheets of the profile's grid as needed
    video = video_in(tmp_path, test_videos)
    profile = stepped_profile(overflow="several")
    parts = math.ceil(steps_of(video, profile) / 2)
    assert parts >= 3
    plan = plan_sheets(video, profile)
    assert plan.parts == tuple(range(1, parts + 1)) and all(len(sheet.layout.places()) == 2 for sheet in plan.sheets)
    assert [position for sheet in plan.sheets for position in sheet.positions] == sorted({position for sheet in plan.sheets
                                                                                          for position in sheet.positions})
    several = stepped_profile(overflow="several")  # Multi-Files: the profile's own since 2.0.100 (D-029)
    result = make_sheet(video, several, program(), threading.Event())
    assert [path.name for path in result.outputs] == [f"clip.mp4_multi.{part:04d}.jpg" for part in range(1, parts + 1)]
    assert all(not QImage(str(path)).isNull() for path in result.outputs)
    assert make_sheet(video, several, program(existing_sheets="skip"), threading.Event()).skipped


def test_multi_files_asks_for_extend_matrix_as_well(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 6: in the reference program Multi-Files works only with "Use Specific timestep" and "Extend Matrix" both on
    video = video_in(tmp_path, test_videos)
    profile = stepped_profile(overflow="leave_out")
    plan = plan_sheets(video, profile)
    assert plan.parts == (0,)  # without Extend Matrix one sheet of the profile's grid, whatever the steps
    result = make_sheet(video, profile, program(), threading.Event())
    assert [path.name for path in result.outputs] == ["clip.mp4.jpg"]


def test_a_part_of_multi_files_carries_its_stamp(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 6: each part has "[001 / 003]" in a corner; the main sheet has none
    video = video_in(tmp_path, test_videos)
    profile = stepped_profile(overflow="several_and_all")
    plan = plan_sheets(video, profile)
    parts = max(plan.parts)
    assert parts >= 3 and plan.parts[0] == 0
    frames = [None] * len(plan.sheets[1].layout.places())
    plain = draw_sheet(plan.sheets[1].layout, frames, profile)
    stamped = draw_sheet(plan.sheets[1].layout, frames, profile, None, part_stamp(1, parts))
    assert plain != stamped  # the stamp is drawn on the sheet
    assert draw_sheet(plan.sheets[0].layout, [None] * len(plan.sheets[0].layout.places()), profile, None, part_stamp(0, parts)) == \
        draw_sheet(plan.sheets[0].layout, [None] * len(plan.sheets[0].layout.places()), profile)  # the main sheet: no stamp


def test_the_stamp_of_a_part_covers_no_tile_and_no_header_line(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 6: the stamp has a line of its own at the top, also when the header is at the bottom or there is no header
    video = video_in(tmp_path, test_videos)
    for header in ("bottom_left", "top_left"):
        profile = stepped_profile(header_position=header, overflow="several")
        plan = plan_sheets(video, profile)
        part, main = plan.sheets[0], plan_sheets(video, stepped_profile(header_position=header, overflow="leave_out")).sheets[0]
        band = stamp_band(profile)
        assert part.layout.rules.header_height == main.layout.rules.header_height + band  # the line is kept free
        frames = [None] * len(part.layout.places())
        clean = draw_sheet(part.layout, frames, profile, None, " ")  # the same line kept free, nothing written in it
        stamped = draw_sheet(part.layout, frames, profile, None, part_stamp(1, 3))
        assert clean.size() == stamped.size()
        margin = part.layout.rules.margin
        rows = [row for row in range(margin + band, stamped.height()) if clean.copy(0, row, stamped.width(), 1) !=
                stamped.copy(0, row, stamped.width(), 1)]
        assert rows == []  # below its own line nothing changed: no tile and no header line is covered


def test_the_main_screenlist_comes_first_and_multi_files_off_gives_one_sheet(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    video = video_in(tmp_path, test_videos)
    result = make_sheet(video, stepped_profile(overflow="several_and_all"), program(), threading.Event())
    assert result.outputs[0].name == "clip.mp4.jpg" and result.outputs[1].name == "clip.mp4_multi.0001.jpg"
    assert plan_sheets(video, stepped_profile(overflow="grow")).parts == (0,)  # without Multi-Files: one sheet, as before
    assert plan_sheets(video, stepped_profile(specific_step_seconds=10.0, overflow="several")).parts == (0,)  # the steps fit one sheet
    extended = plan_sheets(video, stepped_profile(overflow="several_and_all"))
    assert len(extended.sheets[0].layout.places()) > 2 and len(extended.sheets[1].layout.places()) == 2  # the main sheet grows


def test_two_videos_of_one_name_in_one_output_folder_each_keep_their_own_sheet(qtbot: QtBot, test_videos: VideoSamples,
                                                                                tmp_path: Path) -> None:
    # D-026 item 5: two videos of one name from different folders in one Output folder each keep their own sheet
    first, second = video_in(tmp_path, test_videos, "a"), video_in(tmp_path, test_videos, "b")
    out = tmp_path / "out"
    settings = program(own_folder_on=True, own_folder=str(out), name_taken="number_other")
    made = [make_sheet(video, fast_profile(), settings, threading.Event()) for video in (first, second)]
    assert [(result.output.name, result.skipped) for result in made] == [("clip.mp4.jpg", False), ("clip.mp4_(COPY_0001).jpg", False)]
    assert [read_source(result.output) for result in made] == [str(first), str(second)]
    again = [make_sheet(video, fast_profile(), settings, threading.Event()) for video in (first, second)]
    assert [result.output for result in again] == [made[0].output, made[1].output]  # each video writes its own sheet again
    assert sorted(path.name for path in out.iterdir()) == ["clip.mp4.jpg", "clip.mp4_(COPY_0001).jpg"]
    # Skip looks only at the names, as in the reference program: the second video is skipped although its sheet is not there
    skipped = make_sheet(second, fast_profile(), program(own_folder_on=True, own_folder=str(out), existing_sheets="skip"), threading.Event())
    assert (skipped.output.name, skipped.skipped) == ("clip.mp4.jpg", True)


def test_a_sheet_of_another_video_is_kept_and_this_video_takes_a_copy_name(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 items 5 and 8: Skip looks only at the name; Prevent collisions keeps another video's sheet and numbers from _(COPY_0001)
    video = video_in(tmp_path, test_videos)
    old = video.parent / "clip.mp4.jpg"
    settings = program(name_taken="number_other")
    sheetjob.save_image(QImage(8, 8, QImage.Format.Format_RGB32), old, settings, str(tmp_path / "Other" / "clip.mp4"))  # another video's
    result = make_sheet(video, fast_profile(), settings, threading.Event())
    assert (result.output.name, result.skipped, read_source(result.output)) == ("clip.mp4_(COPY_0001).jpg", False, str(video))
    assert read_source(old) == str(tmp_path / "Other" / "clip.mp4")  # the other video's sheet is still there
    again = make_sheet(video, fast_profile(), settings, threading.Event())
    assert again.output == result.output  # its own number again, written over
    skipped = make_sheet(video, fast_profile(), program(name_taken="number_other", existing_sheets="skip"), threading.Event())
    assert (skipped.output, skipped.skipped) == (old, True)  # Skip asks only whether the name is there


@pytest.mark.english_words
@pytest.mark.skipif(cannot_lock_a_folder(), reason="no read-only folder on this system for this user")
def test_a_folder_that_cannot_be_written_fails_before_the_first_frame(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 7, OR-4: found before any frame is taken, with the message of a sheet that cannot be saved
    video = video_in(tmp_path, test_videos)
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o555)
    frames_taken: list[int] = []

    def progress(_: Video, done: int, __: int) -> None:
        frames_taken.append(done)

    try:
        with pytest.raises(OSError, match="could not be saved"):
            make_sheet(video, fast_profile(), program(own_folder_on=True, own_folder=str(locked)), threading.Event(), progress)
    finally:
        locked.chmod(0o755)
    assert frames_taken == []


def test_each_part_is_saved_before_the_next_is_drawn_and_its_frames_let_go(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path,
                                                                           monkeypatch: pytest.MonkeyPatch) -> None:
    # D-026 item 6: Multi-Files keeps no drawn sheet and no frame a later sheet does not need
    video = video_in(tmp_path, test_videos)
    profile = stepped_profile(overflow="several")  # Multi-Files, the profile's own (D-029)
    plan = plan_sheets(video, profile)
    assert len(plan.sheets) >= 3 and all(len(sheet.positions) == 2 for sheet in plan.sheets[:-1])
    grabbed: list[weakref.ref[Frame]] = []
    original_grab = sheetjob.grab_frame

    def grab(path: Video, stream_index: int, position_seconds: float, width: int, height: int,
             odd_rotation_clockwise: float | None = None, cancelled: threading.Event | None = None) -> Frame:
        frame = original_grab(path, stream_index, position_seconds, width, height, odd_rotation_clockwise, cancelled)
        grabbed.append(weakref.ref(frame))
        return frame

    seen: list[tuple[int, int, int]] = []  # at the first frame of each later sheet: sheets saved, frames of earlier sheets still held

    def progress(_: Video, done: int, __: int) -> None:
        if done > 2 and done % 2 == 1:
            gc.collect()
            earlier = grabbed[:done - 1]
            seen.append((done, len(list(video.parent.glob("clip.mp4_multi.*.jpg"))), sum(reference() is not None for reference in earlier)))

    monkeypatch.setattr(sheetjob, "grab_frame", grab)
    result = make_sheet(video, profile, program(), threading.Event(), progress)
    assert [path.name for path in result.outputs] == [f"clip.mp4_multi.{part:04d}.jpg" for part in range(1, len(plan.sheets) + 1)]
    assert seen == [(done, (done - 1) // 2, 0) for done in range(3, 2 * len(plan.sheets), 2)]


def test_a_video_cancelled_at_a_later_part_keeps_none_of_its_sheets(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 8 (0.0.63): each part of Multi-Files is saved at once; a cancel at part 2 of 3 left part 1 behind
    video = video_in(tmp_path, test_videos)
    profile = stepped_profile(overflow="several")  # Multi-Files, the profile's own (D-029)
    assert len(plan_sheets(video, profile).sheets) >= 3
    cancelled = threading.Event()
    parts_saved: list[int] = []

    def progress(_: Video, done: int, __: int) -> None:
        if done == 3:  # the first frame of part 2: part 1 is saved
            parts_saved.append(len(list(video.parent.glob("clip.mp4_multi.*.jpg"))))
            cancelled.set()

    with pytest.raises(Cancelled):
        make_sheet(video, profile, program(frame_files_on=True), cancelled, progress)
    assert parts_saved == [1]
    assert sorted(path.name for path in video.parent.iterdir()) == ["clip.mp4"]


def test_a_date_that_cannot_be_set_keeps_the_sheets_with_a_note(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path,
                                                                monkeypatch: pytest.MonkeyPatch) -> None:
    # D-026 item 9 (0.0.63): a share that refuses dates still gets its sheets; the problem is reported, not fatal
    video = video_in(tmp_path, test_videos)

    def no_date(video: Path, sheet: Path) -> None:
        raise OSError(f"the video's date and time could not be set on {sheet} (test)")

    monkeypatch.setattr(sheetjob, "copy_date", no_date)
    result = make_sheet(video, stepped_profile(overflow="several_and_all"), program(), threading.Event())
    assert len(result.outputs) > 1 and all(path.is_file() for path in result.outputs)
    assert len(result.notes) == len(result.outputs) and all("could not be set" in note for note in result.notes)


def test_the_clock_of_one_sheet_stands_still_while_the_run_is_held() -> None:
    # D-018 item 15: a person who reads the Stop question never loses the video, and the clock goes on with the time it had left
    signal = RunSignal()
    over = threading.Event()
    clock = SheetClock(6.0, over.set, signal)
    started = time.monotonic()
    clock.start()
    try:
        threading.Event().wait(2.0)
        ran = time.monotonic() - started  # what really ran, so a slow machine never makes this test wrong
        signal.hold()  # the person pressed Stop
        assert not over.wait(5.0)  # longer than the time the clock had left: one that kept running would have fired here
        signal.go()  # Continue processing
        went_on = time.monotonic()
        assert over.wait(20)  # the sheet really takes too long, so the video is still stopped
        waited = time.monotonic() - went_on
        assert 1.0 < waited < 6.0 - ran + 1.0  # it went on with the time it had left, not with the whole time again
    finally:
        clock.stop()


def test_a_video_that_begins_while_the_run_is_held_gets_no_clock_yet() -> None:
    # D-018 item 15: a video the pool had just started when Stop was pressed must not have its clock running either
    signal = RunSignal()
    over = threading.Event()
    signal.hold()
    clock = SheetClock(0.4, over.set, signal)
    clock.start()
    try:
        assert not over.wait(1.0)  # no clock runs while the run is held
        signal.go()
        assert over.wait(5)  # it begins when the run goes on
    finally:
        clock.stop()


def test_the_clock_of_one_sheet_is_stopped_with_the_video() -> None:
    # D-017: when the video is done the clock is gone, and a hold or a go afterwards starts no new one
    signal = RunSignal()
    over = threading.Event()
    clock = SheetClock(30.0, over.set, signal)
    clock.start()
    clock.stop()
    signal.hold()
    signal.go()
    assert clock._timer is None and not over.is_set()  # no clock is left running for a video that is done


def test_a_video_stands_still_at_its_step_point_while_the_run_is_held(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-018 item 15: the hold really bites inside a video: no frame is taken while the run is held
    video = tmp_path / "held.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    signal = RunSignal()
    steps: list[int] = []
    done = threading.Event()

    def progress(_video: object, number: int, _total: int) -> None:
        steps.append(number)
        if number == 1:
            signal.hold()  # the person presses Stop after the first frame

    def work() -> None:
        try:
            make_sheet(video, stepped_profile(), program(), signal, progress)
        finally:
            done.set()

    worker = threading.Thread(target=work)
    worker.start()
    try:
        while not steps and not done.is_set():
            threading.Event().wait(0.05)  # waiting for the first frame
        threading.Event().wait(1.0)
        held_at = len(steps)
        threading.Event().wait(1.0)
        assert len(steps) == held_at  # no frame is taken while the run is held
        assert not done.is_set()  # and the video is not finished either
    finally:
        signal.go()  # Continue processing
        worker.join(60)
    assert done.is_set() and len(steps) > held_at  # it went on where it stood and finished the video
    assert (tmp_path / "held.mp4.jpg").exists()


def test_a_video_held_longer_than_its_time_limit_is_still_made(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path,
                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018 item 15: the Longest time for one sheet does not count the time the person spends reading the Stop question
    video = tmp_path / "slow.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    # room enough for the real work of one small video, so only the held time can make this limit run out
    monkeypatch.setattr(sheetjob, "sheet_timeout_seconds", lambda settings: 5.0)  # pyrefly: ignore[implicit-any-lambda]
    signal = RunSignal()
    held_once = threading.Event()
    result: list[object] = []

    def progress(_video: object, number: int, _total: int) -> None:
        if number == 1 and not held_once.is_set():
            held_once.set()
            signal.hold()  # the person presses Stop after the first frame

    def work() -> None:
        try:
            result.append(make_sheet(video, stepped_profile(), program(), signal, progress))
        except Exception as error:  # noqa: BLE001 - the test says what went wrong
            result.append(error)

    worker = threading.Thread(target=work)
    worker.start()
    try:
        assert held_once.wait(30)
        threading.Event().wait(7.0)  # longer than the Longest time for one sheet, spent reading the question
        assert not result  # the video is held, not thrown away
    finally:
        signal.go()  # Continue processing
        worker.join(60)
    assert not worker.is_alive() and len(result) == 1
    assert not isinstance(result[0], Exception), result[0]  # the time limit did not count the held time
    assert (tmp_path / "slow.mp4.jpg").exists()  # the sheet of that video is really there
