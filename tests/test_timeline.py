import pytest

from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, automatic_grid, rows_for_shape
from chrono_thumbnails.core.positions import Cut, CutUnit
from chrono_thumbnails.core.simplegrid import SimpleGridRules, extended, simple_grid
from chrono_thumbnails.core.specialgrid import PRESETS, Place, tile_places
from chrono_thumbnails.core.timeline import (Density, Flow, Part, TimelineRules, place_order, places_needed, substitute_positions,
                                             timeline_positions)
from chrono_thumbnails.engine.grab import Frame, is_single_colour

# --- Version ------------------------------------------------------------
__version__ = "test_timeline.py 0.0.58"

# --- Version history ----------------------------------------------------
# v0.0.58: Initial: the Timeline Flow and the options of the Advanced Timeline Control (D-024)

SEED = "/videos/clip.mp4|600.0"


def gaps(positions: list[float]) -> list[float]:
    return [round(later - earlier, 6) for earlier, later in zip(positions, positions[1:])]


def test_without_options_the_frames_are_spread_evenly_between_the_cuts() -> None:
    # D-024 item 2: nothing changes from D-003 item 6 when every option is off
    positions = timeline_positions(600, 0.04, 20, TimelineRules(Cut(10), Cut(19)), SEED)
    assert positions[0] == 10 and positions[-1] == 581
    assert set(gaps(positions)) == {round(571 / 19, 6)}


def test_the_first_and_last_frame_at_the_very_start_and_end_take_a_place_of_their_own() -> None:
    # D-024 item 3: the cut keeps the spread away from the start and the end, the two extra frames do not
    rules = TimelineRules(Cut(10), Cut(19), first_at_start=True, last_at_end=True)
    positions = timeline_positions(600, 0.04, 20, rules, SEED)
    assert len(positions) == 20
    assert positions[0] == 0 and positions[-1] == pytest.approx(599.96)
    assert positions[1] == 10 and positions[-2] == 581
    assert set(gaps(positions[1:-1])) == {round(571 / 17, 6)}


def test_without_a_cut_the_very_start_and_end_add_no_second_frame() -> None:
    positions = timeline_positions(600, 0.04, 3, TimelineRules(first_at_start=True, last_at_end=True), SEED)
    assert positions == [0, pytest.approx(299.98), pytest.approx(599.96)]


def test_the_very_start_and_end_leave_a_place_for_the_spread() -> None:
    rules = TimelineRules(Cut(10), Cut(10), first_at_start=True, last_at_end=True)
    assert timeline_positions(100, 0.04, 2, rules, SEED) == [0, 50]  # the end gives way first
    assert timeline_positions(100, 0.04, 1, rules, SEED) == [50]


def test_a_specific_timestep_takes_a_frame_every_step_until_the_places_are_full() -> None:
    # D-024 item 4
    rules = TimelineRules(Cut(10), Cut(0), step_seconds=150)
    assert timeline_positions(600, 0.04, 3, rules, SEED) == [10, 160, 310]
    assert timeline_positions(600, 0.04, 10, rules, SEED) == [10, 160, 310, 460]  # fewer steps than places: the rest stays empty
    assert places_needed(600, 0.04, rules) == 4


def test_a_specific_timestep_keeps_the_very_start_and_end() -> None:
    rules = TimelineRules(Cut(10), Cut(0), first_at_start=True, last_at_end=True, step_seconds=150)
    assert places_needed(600, 0.04, rules) == 6
    assert timeline_positions(600, 0.04, 6, rules, SEED) == [0, 10, 160, 310, 460, pytest.approx(599.96)]
    assert timeline_positions(600, 0.04, 4, rules, SEED) == [0, 10, 160, pytest.approx(599.96)]


def test_a_step_that_ends_on_the_last_frame_needs_no_extra_frame_at_the_end() -> None:
    assert places_needed(600.04, 0.04, TimelineRules(last_at_end=True, step_seconds=150)) == 5  # 0, 150, ... 600: the last frame


def test_extend_matrix_grows_the_automatic_and_the_simple_grid() -> None:
    # D-024 item 4: the most rows do not count with Extend Matrix; the Simple matrix gets rows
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


def test_randomize_moves_each_position_within_its_share_of_the_step_and_the_cuts() -> None:
    # D-024 item 5: reproducible from the seed, never outside the cuts
    even = timeline_positions(600, 0.04, 11, TimelineRules(Cut(50), Cut(50)), SEED)
    rules = TimelineRules(Cut(50), Cut(50), randomize_percent=20)
    moved = timeline_positions(600, 0.04, 11, rules, SEED)
    assert moved == timeline_positions(600, 0.04, 11, rules, SEED)
    assert moved != even
    assert moved != timeline_positions(600, 0.04, 11, rules, "/videos/other.mp4|600.0")
    assert all(50 <= position <= 550 for position in moved)
    assert all(abs(after - before) <= 0.2 * 50 + 1e-9 for before, after in zip(even, moved))
    wild = timeline_positions(600, 0.04, 11, TimelineRules(Cut(50), Cut(50), randomize_percent=500), SEED)
    assert all(50 <= position <= 550 for position in wild) and wild == sorted(wild)


def test_the_intro_taken_oftener_gets_frames_closer_together() -> None:
    # D-024 item 6: 100 s intro at 4 times the density of the other 300 s: 4 x 100 + 300 = 700 shares over 14 spaces
    intro = Part(Cut(100), Density.OFTENER, oftener=4)
    positions = timeline_positions(400, 1e-9, 15, TimelineRules(intro=intro), SEED)
    assert len(positions) == 15
    assert positions[0] == 0 and positions[-1] == pytest.approx(400)
    assert positions[8] == pytest.approx(100)  # 8 of the 14 spaces fall in the intro
    assert set(gaps(positions[:9])) == {12.5}
    assert set(gaps(positions[8:])) == {50}


def test_the_outro_taken_rarely_and_an_intro_of_each_n_seconds() -> None:
    # 300 s at weight 1 and a 100 s outro at 1/4: 325 shares over 13 spaces, so the outro gets one space of 100 s
    outro = Part(Cut(25, CutUnit.PERCENT), Density.RARELY, rarely=4)
    positions = timeline_positions(400, 1e-9, 14, TimelineRules(outro=outro), SEED)
    assert set(gaps(positions[:-1])) == {25}
    assert positions[-1] - positions[-2] == pytest.approx(100)
    intro = Part(Cut(100), Density.EACH, each_seconds=20)
    positions = timeline_positions(400, 1e-9, 15, TimelineRules(intro=intro), SEED)
    assert positions[:6] == pytest.approx([0, 20, 40, 60, 80, 100])
    assert len(positions) == 15
    assert set(gaps(positions[5:])) == {round(300 / 9, 6)}


def test_intro_steps_that_need_more_places_than_there_are_share_them() -> None:
    intro = Part(Cut(100), Density.EACH, each_seconds=1)
    positions = timeline_positions(400, 0.04, 5, TimelineRules(Cut(0), Cut(0), intro=intro), SEED)
    assert positions[0] == 0 and positions[-1] == pytest.approx(399.96) and positions == sorted(positions)


@pytest.mark.parametrize("rules", [
    TimelineRules(step_seconds=0), TimelineRules(step_seconds=float("nan")), TimelineRules(step_seconds=1e-320),
    TimelineRules(randomize_percent=-1), TimelineRules(intro=Part(Cut(-5), Density.OFTENER, oftener=2)),
    TimelineRules(intro=Part(Cut(101, CutUnit.PERCENT), Density.OFTENER, oftener=2)),
    TimelineRules(outro=Part(Cut(5), Density.RARELY, rarely=0)), TimelineRules(outro=Part(Cut(5), Density.EACH, each_seconds=-1)),
])
def test_impossible_timeline_values_are_refused(rules: TimelineRules) -> None:
    # OR-4: a bad value fails that video alone, with a message
    with pytest.raises(ValueError):
        timeline_positions(600, 0.04, 10, rules, SEED)


def test_an_unused_density_value_is_not_checked() -> None:
    assert len(timeline_positions(600, 0.04, 10, TimelineRules(intro=Part(Cut(5), Density.OFTENER, oftener=2, rarely=0)), SEED)) == 10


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


def test_a_frame_of_one_colour_is_tried_again_a_little_later() -> None:
    # D-024 item 7: up to half way to the next frame; the last frame looks back
    assert substitute_positions([0, 60, 120], 0) == [10, 20, 30]
    assert substitute_positions([0, 60, 120], 2) == [110, 100, 90]
    assert substitute_positions([50], 0) == []
    assert substitute_positions([5, 5], 0) == []


def test_a_frame_of_one_colour_is_recognised_within_the_tolerance() -> None:
    assert is_single_colour(Frame(0, 2, 2, bytes([0, 0, 0]) * 3 + bytes([20, 20, 20])))
    assert is_single_colour(Frame(0, 2, 1, bytes([200, 30, 90, 210, 40, 100])))
    assert not is_single_colour(Frame(0, 2, 1, bytes([0, 0, 0, 255, 255, 255])))
    assert not is_single_colour(Frame(0, 2, 1, bytes([0, 0, 0, 0, 0, 200])))
