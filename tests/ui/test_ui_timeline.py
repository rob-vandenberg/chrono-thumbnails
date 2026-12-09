import threading
from pathlib import Path

import pytest
from PySide6.QtGui import QColor
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.engine.grab import Frame
from chrono_thumbnails.engine.tools import ToolError
from chrono_thumbnails.ui import sheetjob
from chrono_thumbnails.engine.sheetrules import timeline_rules
from chrono_thumbnails.ui.sheetjob import make_sheet_image, not_yet_working
from tests.conftest import VideoSamples
from tests.ui.test_ui_sheet import fast_profile

# --- Version ------------------------------------------------------------
__version__ = "test_ui_timeline.py 3.0.133"

# --- Version history ----------------------------------------------------
# v3.0.133: Tests run in Dutch too; a test of the US English words is marked english_words (D-034)
# v3.0.132: timeline_rules comes from engine/sheetrules.py (D-034)
# v2.0.100: What does not fit the grid is one choice (D-029)
# v0.0.66: The stepping of the reference program: the first frame one step in, one try for a frame of one colour (D-024)
# v0.0.64: The stand-ins for reading and grabbing take the Cancel argument of 0.0.63
# v0.0.58: Initial: the Advanced Timeline Control and the Timeline Flow through the work for one video (D-024)

type Grab = tuple[float, int, int]  # (position, width, height)


def simple_profile(**values: int | float | str | bool) -> Profile:
    """A Simple matrix of 3 x 2 tiles of 32 x 18 on the 3-second, 10 frames per second test video, without cuts, header or time."""
    profile = fast_profile()
    for key, value in {"grid_mode": "simple", "simple_columns": 3, "simple_rows": 2, "simple_tile_width": 32, "time_on": False,
                       "header_template": "", **values}.items():
        profile.set(key, value)
    return profile


def green(position: float) -> int:
    return min(255, round(position * 80))


def recording_grab(monkeypatch: pytest.MonkeyPatch, black_before: float = -1.0, failing: float | None = None) -> list[Grab]:
    """Replaces the frame grab: a frame is black before `black_before` seconds, after it red with the position as its green and one
    blue pixel; the grab at `failing` fails."""
    grabs: list[Grab] = []

    def fake(video: Path, stream: int, position: float, width: int, height: int, odd: float | None,
                  cancelled: object = None) -> Frame:
        grabs.append((position, width, height))
        if failing is not None and position == pytest.approx(failing):
            raise ToolError("no frame")
        colour = bytes([0, 0, 0]) if position < black_before else bytes([255, green(position), 0])
        rgb = colour * (width * height - 1) + (colour if position < black_before else bytes([0, 0, 255]))  # one blue pixel
        return Frame(position, width, height, rgb)

    monkeypatch.setattr(sheetjob, "grab_frame", fake)
    return grabs


def test_the_timeline_options_take_effect(qtbot: QtBot) -> None:
    # D-024: none of them stops a run any more
    profile = Profile("x")
    for key, value in (("specific_step_on", True), ("randomize_on", True), ("intro_on", True), ("outro_on", True),
                       ("replace_single_colour_frames", True), ("timeline_flow", "shuffle")):
        profile.set(key, value)
    assert not_yet_working(profile, ProgramSettings()) == []
    rules = timeline_rules(profile)
    assert (rules.step_seconds, rules.randomize_percent, rules.first_at_start, rules.last_at_end) == (150, 10, True, True)
    assert rules.intro is not None and rules.outro is not None


def test_the_frames_fill_the_places_in_the_timeline_flow(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-024 item 1: the frames are taken in time order; Column by Column puts the second one under the first
    recording_grab(monkeypatch)
    row = make_sheet_image(test_videos.plain, simple_profile(timeline_flow="row_by_row"), threading.Event())
    column = make_sheet_image(test_videos.plain, simple_profile(timeline_flow="column_by_column"), threading.Event())
    assert row.layout.grid == column.layout.grid
    step = 2.9 / 5  # six frames from 0 to 2.9 s
    second_in_row, first_below = (5 + 32 + 5 + 10, 5 + 10), (5 + 10, 5 + 18 + 5 + 10)  # pixels inside place 2 and place 4
    assert (row.image.pixelColor(*second_in_row).green(), row.image.pixelColor(*first_below).green()) == (green(step), green(3 * step))
    assert (column.image.pixelColor(*second_in_row).green(), column.image.pixelColor(*first_below).green()) == (green(2 * step), green(step))
    shuffled = [make_sheet_image(test_videos.plain, simple_profile(timeline_flow="shuffle"), threading.Event()).image for _ in range(2)]
    assert shuffled[0] == shuffled[1]  # the same video gets the same order every time


def test_a_specific_timestep_with_extend_matrix_adds_rows(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-024 item 4: a frame every 0.25 s from 0.25 s on is 11 steps of the 2.9 s: 3 x 2 tiles grow to 3 x 4; without Extend
    # Matrix the rows follow the steps and stay at 2
    grabs = recording_grab(monkeypatch)
    profile = simple_profile(specific_step_on=True, specific_step_seconds=0.25, overflow="grow", first_frame_at_start=False,
                             last_frame_at_end=False)
    sheet = make_sheet_image(test_videos.plain, profile, threading.Event())
    assert (sheet.layout.grid.columns, sheet.layout.grid.rows) == (3, 4)
    assert [position for position, _, _ in grabs] == pytest.approx([index * 0.25 for index in range(1, 12)])
    grabs.clear()
    profile.set("overflow", "leave_out")
    sheet = make_sheet_image(test_videos.plain, profile, threading.Event())
    assert (sheet.layout.grid.columns, sheet.layout.grid.rows) == (3, 2)
    assert [position for position, _, _ in grabs] == pytest.approx([index * 0.25 for index in range(1, 7)])


def test_a_frame_of_one_colour_is_replaced_by_one_a_little_later(qtbot: QtBot, test_videos: VideoSamples,
                                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    # D-024 item 7: the first frame (0 s) is black; the try is the middle of the step to the next frame, as in the reference
    grabs = recording_grab(monkeypatch, black_before=0.15)
    profile = simple_profile(replace_single_colour_frames=True, timeline_flow="row_by_row", first_frame_at_start=True,
                             last_frame_at_end=True)
    sheet = make_sheet_image(test_videos.plain, profile, threading.Event())
    step = 2.9 / 5
    assert [position for position, _, _ in grabs[:3]] == pytest.approx([0, step / 2, step])
    assert sheet.image.pixelColor(10, 10) == QColor(255, green(step / 2), 0)  # the first place got the try, not the black one
    grabs.clear()
    profile.set("replace_single_colour_frames", False)
    sheet = make_sheet_image(test_videos.plain, profile, threading.Event())
    assert len(grabs) == 6
    assert sheet.image.pixelColor(10, 10) == QColor(0, 0, 0)


def test_a_try_that_fails_or_stays_one_colour_keeps_the_frame(qtbot: QtBot, test_videos: VideoSamples,
                                                             monkeypatch: pytest.MonkeyPatch) -> None:
    # OR-4: a substitute that cannot be taken never fails the video
    step = 2.9 / 5
    grabs = recording_grab(monkeypatch, black_before=10.0, failing=step / 2)
    sheet = make_sheet_image(test_videos.plain, simple_profile(replace_single_colour_frames=True, first_frame_at_start=True,
                                                               last_frame_at_end=True), threading.Event())
    assert len(grabs) == 6 * 2  # every frame is black: one try each
    assert sheet.image.pixelColor(10, 10) == QColor(0, 0, 0)


@pytest.mark.english_words
def test_a_bad_timeline_value_fails_that_video_with_a_message(qtbot: QtBot, test_videos: VideoSamples) -> None:
    # OR-4
    profile = simple_profile(specific_step_on=True, specific_step_seconds=0.0)
    with pytest.raises(ValueError, match="Frames: one every"):
        make_sheet_image(test_videos.plain, profile, threading.Event())
