import pytest

from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, automatic_grid, rows_for_shape
from chrono_thumbnails.core.positions import Cut, CutUnit
from chrono_thumbnails.core.simplegrid import SimpleGridRules, extended, fewer_rows, simple_grid
from chrono_thumbnails.core.specialgrid import PRESETS, Place, tile_places
from chrono_thumbnails.core.timeline import (Density, Flow, Part, TimelineRules, base_step, place_order, places_needed,
                                             substitute_positions, timeline_positions)
from chrono_thumbnails.engine.grab import Frame, is_single_colour

# --- Version ------------------------------------------------------------
__version__ = "test_timeline.py 0.0.66"

# --- Version history ----------------------------------------------------
# v0.0.66: The stepping of the reference program: the step from the Capture boxes, the intro and outro conditions, Randomize
#          with a new draw every run and one try for a frame of one colour (D-024)
# v0.0.58: Initial: the Timeline Flow and the options of the Advanced Timeline Control (D-024)

SEED = "/videos/clip.mp4|600.0"


def gaps(positions: list[float]) -> list[float]:
    return [round(later - earlier, 6) for earlier, later in zip(positions, positions[1:])]


def test_the_step_follows_the_capture_boxes() -> None:
    # D-024 item 2: the part between the cuts divided by the tiles less one, by the tiles, or by one more than the tiles
    span = TimelineRules()
    assert timeline_positions(100, 1e-9, 4, span) == pytest.approx([20, 40, 60, 80])  # neither box: no frame at either end
    first = TimelineRules(first_at_start=True)
    assert timeline_positions(100, 1e-9, 4, first) == pytest.approx([0, 25, 50, 75])
    last = TimelineRules(last_at_end=True)
    assert timeline_positions(100, 1e-9, 4, last) == pytest.approx([25, 50, 75, 100])
    both = TimelineRules(first_at_start=True, last_at_end=True)
    assert timeline_positions(100, 1e-9, 4, both) == pytest.approx([0, 100 / 3, 200 / 3, 100])
    assert base_step(100, 4, span) == pytest.approx(20) and base_step(100, 4, both) == pytest.approx(100 / 3)


def test_the_cuts_hold_the_frames_and_the_first_frame_sits_at_the_end_of_the_cut() -> None:
    # D-024 item 2: "the very start" is the start of the cut video, as the reference program's help says
    rules = TimelineRules(Cut(10), Cut(19), first_at_start=True, last_at_end=True)
    positions = timeline_positions(600, 0.04, 20, rules)
    assert len(positions) == 20 and positions[0] == 10 and positions[-1] == pytest.approx(581)
    assert gaps(positions) == pytest.approx([571 / 19] * 19)
    without = timeline_positions(600, 0.04, 20, TimelineRules(Cut(10), Cut(19)))
    assert without[0] == pytest.approx(10 + 571 / 21) and without[-1] == pytest.approx(10 + 20 * 571 / 21)


def test_a_specific_timestep_takes_a_frame_every_step_until_the_places_are_full() -> None:
    # D-024 item 4: the first frame one step in, or at the start of the cut video with Capture the first frame
    rules = TimelineRules(Cut(10), Cut(0), step_seconds=150)
    assert timeline_positions(600, 0.04, 3, rules) == pytest.approx([160, 310, 460])
    assert timeline_positions(600, 0.04, 10, rules) == pytest.approx([160, 310, 460])  # fewer steps than places
    assert places_needed(600, 0.04, rules) == 3
    with_first = TimelineRules(Cut(10), Cut(0), first_at_start=True, step_seconds=150)
    assert timeline_positions(600, 0.04, 6, with_first) == pytest.approx([10, 160, 310, 460])
    assert places_needed(600, 0.04, with_first) == 4


def test_capture_the_last_frame_does_nothing_with_a_specific_timestep() -> None:
    # D-024 item 3: the reference program allows it only while Use Specific timestep is off
    stepped = TimelineRules(first_at_start=True, step_seconds=150)
    with_last = TimelineRules(first_at_start=True, last_at_end=True, step_seconds=150)
    assert timeline_positions(600, 0.04, 5, with_last) == timeline_positions(600, 0.04, 5, stepped)
    assert places_needed(600, 0.04, with_last) == places_needed(600, 0.04, stepped)


def test_extend_matrix_grows_the_automatic_and_the_simple_grid() -> None:
    # D-024 item 4: the most rows do not count with Extend Matrix; the Simple matrix gets rows, and without it loses them
    rules = AutoGridRules(1920, 1080, 5, 0, 5, 5, 60, 3, 9, 25)
    capped = automatic_grid(36000, 16 / 9, rules)
    assert capped.rows == rows_for_shape(9, 16 / 9)
    grown = automatic_grid(36000, 16 / 9, rules, at_least=capped.frames + 1)
    assert grown.frames > capped.frames and grown.rows > capped.rows
    assert automatic_grid(60, 16 / 9, rules, at_least=7).frames >= 7
    simple = SimpleGridRules(4, 2, 100, True, False, False, False)
    assert extended(simple, 13).rows == 4
    assert extended(simple, 3).rows == 2  # never fewer rows than Y Tiles
    assert simple_grid(160, 90, extended(simple, 13), rules) == Grid(4, 4, 100, 56)
    assert fewer_rows(simple, 3).rows == 1 and fewer_rows(simple, 5).rows == 2  # without Extend Matrix the rows follow the steps
    assert fewer_rows(simple, 40).rows == 2  # never more rows than the Y Tiles


def test_randomize_stretches_each_step_by_chance_and_keeps_the_frames_in_the_cuts() -> None:
    # D-024 item 5: the reference program draws new numbers every run, so the same video gives another sheet
    rules = TimelineRules(Cut(50), Cut(50), first_at_start=True, randomize_percent=40)
    runs = [timeline_positions(600, 0.04, 11, rules) for _ in range(3)]
    assert runs[0] != runs[1] or runs[1] != runs[2]
    for positions in runs:
        assert len(positions) == 11 and positions == sorted(positions)
        assert all(50 <= position <= 550 for position in positions)
    even = timeline_positions(600, 0.04, 11, TimelineRules(Cut(50), Cut(50), first_at_start=True))
    steps = [round(later - earlier, 6) for earlier, later in zip(even, even[1:])]
    assert set(steps) == {round(500 / 11, 6)}
    wild = timeline_positions(600, 0.04, 11, TimelineRules(Cut(50), Cut(50), randomize_percent=500))
    assert all(50 <= position <= 550 for position in wild) and wild == sorted(wild)


def test_times_oftener_and_each_seconds_ask_for_the_specific_timestep() -> None:
    # D-024 item 6: in the reference program they change the step only with Use Specific timestep on
    intro = Part(Cut(100), Density.OFTENER, oftener=4)
    plain = timeline_positions(400, 1e-9, 10, TimelineRules(first_at_start=True, intro=intro))
    assert gaps(plain) == pytest.approx([400 / 10] * 9)  # without the timestep the intro changes nothing
    stepped = timeline_positions(400, 1e-9, 14, TimelineRules(first_at_start=True, step_seconds=40, intro=intro))
    assert stepped[:5] == pytest.approx([0, 10, 20, 30, 40])  # the intro takes a frame every 10 s instead of every 40 s
    assert stepped[10:] == pytest.approx([100, 140, 180, 220])  # past the intro the step is the specific timestep again
    each = Part(Cut(100), Density.EACH, each_seconds=20)
    with_each = timeline_positions(400, 1e-9, 8, TimelineRules(first_at_start=True, step_seconds=50, intro=each))
    assert with_each == pytest.approx([0, 20, 40, 60, 80, 100, 150, 200])


def test_times_rarely_always_changes_the_step_and_the_middle_makes_up_for_it() -> None:
    # D-024 item 6: "times rarely" has no such condition; without the timestep the middle keeps the number of frames
    outro = Part(Cut(100), Density.RARELY, rarely=4)
    positions = timeline_positions(400, 1e-9, 9, TimelineRules(first_at_start=True, outro=outro))
    assert len(positions) == len(set(positions)) and positions == sorted(positions) and positions[-1] <= 400
    steps = gaps(positions)
    assert max(steps) > 3 * steps[0]  # the outro's frames lie much further apart than those before it
    assert steps[0] < 400 / 9  # the middle takes the frames the outro no longer uses, so its step is smaller than the plain one
    assert len(positions) <= 9  # a step that reaches the end leaves the places that are left empty, as a timestep does


def test_the_intro_and_the_outro_together_never_outrun_the_video() -> None:
    # D-024 item 6: both are made smaller in proportion
    intro = Part(Cut(80, CutUnit.PERCENT), Density.RARELY, rarely=2)
    outro = Part(Cut(80, CutUnit.PERCENT), Density.RARELY, rarely=2)
    positions = timeline_positions(400, 1e-9, 8, TimelineRules(first_at_start=True, intro=intro, outro=outro))
    assert positions == pytest.approx([0, 100, 200, 300, 400])  # 80 % and 80 % become 50 % and 50 % of the 400 seconds
    assert len(positions) == len(set(positions)) and positions[-1] <= 400


@pytest.mark.parametrize("rules", [
    TimelineRules(step_seconds=0), TimelineRules(step_seconds=float("nan")), TimelineRules(step_seconds=1e-320),
    TimelineRules(randomize_percent=-1), TimelineRules(intro=Part(Cut(-5), Density.OFTENER, oftener=2)),
    TimelineRules(intro=Part(Cut(101, CutUnit.PERCENT), Density.OFTENER, oftener=2)),
    TimelineRules(outro=Part(Cut(5), Density.RARELY, rarely=0)), TimelineRules(outro=Part(Cut(5), Density.EACH, each_seconds=-1)),
])
def test_impossible_timeline_values_are_refused(rules: TimelineRules) -> None:
    # OR-4: a bad value fails that video alone, with a message
    with pytest.raises(ValueError):
        timeline_positions(600, 0.04, 10, rules)


def test_an_unused_density_value_is_not_checked() -> None:
    assert len(timeline_positions(600, 0.04, 10, TimelineRules(intro=Part(Cut(5), Density.OFTENER, oftener=2, rarely=0)))) == 10


def test_the_timeline_flow_fills_the_places_row_by_row_column_by_column_or_shuffled() -> None:
    # D-024 item 1
    places = tile_places(Grid(3, 2, 10, 10), None, 0, 0)
    assert place_order(places, Flow.ROW_BY_ROW, SEED) == [0, 1, 2, 3, 4, 5]
    assert place_order(places, Flow.COLUMN_BY_COLUMN, SEED) == [0, 3, 1, 4, 2, 5]
    many = tile_places(Grid(8, 8, 10, 10), None, 0, 0)
    shuffled = place_order(many, Flow.SHUFFLE, SEED)
    assert sorted(shuffled) == list(range(64)) and shuffled != list(range(64))
    assert shuffled == place_order(many, Flow.SHUFFLE, SEED)
    assert shuffled != place_order(many, Flow.SHUFFLE, "/videos/other.mp4|600.0")


def test_column_by_column_in_a_special_layout_goes_by_left_edges_then_tops() -> None:
    places = tile_places(Grid(4, 4, 10, 10), PRESETS[2], 0, 0)  # two large tiles on top, two rows of four small ones below
    order = place_order(places, Flow.COLUMN_BY_COLUMN, SEED)
    assert [(places[number].left, places[number].top) for number in order] == [
        (0, 0), (0, 20), (0, 30), (10, 20), (10, 30), (20, 0), (20, 20), (20, 30), (30, 20), (30, 30)]
    assert place_order([Place(5, 0, 1, 1), Place(0, 9, 1, 1)], Flow.ROW_BY_ROW, SEED) == [0, 1]


def test_a_frame_of_one_colour_is_tried_once_in_the_middle_of_the_step() -> None:
    # D-024 item 7: the reference program tries the middle of the step to the next frame, once; the last frame looks back
    assert substitute_positions([0, 60, 120], 0) == [30]
    assert substitute_positions([0, 60, 120], 2) == [90]
    assert substitute_positions([50], 0) == []
    assert substitute_positions([5, 5], 0) == []


def test_a_frame_of_one_colour_is_recognised_within_the_tolerance() -> None:
    assert is_single_colour(Frame(0, 2, 2, bytes([0, 0, 0]) * 3 + bytes([20, 20, 20])))
    assert is_single_colour(Frame(0, 2, 1, bytes([200, 30, 90, 210, 40, 100])))
    assert not is_single_colour(Frame(0, 2, 1, bytes([0, 0, 0, 255, 255, 255])))
    assert not is_single_colour(Frame(0, 2, 1, bytes([0, 0, 0, 0, 0, 200])))
