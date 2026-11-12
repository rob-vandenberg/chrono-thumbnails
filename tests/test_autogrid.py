import dataclasses
import math
import time

import pytest

from chrono_thumbnails.core.autogrid import AutoGridRules, GridError, automatic_grid, frames_needed, grid_of_rows, rows_for_shape, sheet_size

# --- Version ------------------------------------------------------------
__version__ = "test_autogrid.py 0.0.41"

# --- Version history ----------------------------------------------------
# v0.0.41: The rows for a shape are rounded down: a 3:4 video starts at 6x2
# v0.0.38: The smallest and largest grid per shape come from the fewest and most rows of a square video
# v0.0.26: The smallest grid per shape comes from the largest tile width
# v0.0.24: The row-by-row grid: the owner's grids, the extra column, a portrait video; the column search test is gone
# v0.0.4: The project is called Chrono Thumbnails
# v0.0.3: The quick search matches the full search; an enormous sheet is quick
# v0.0.2: Absurd frame counts finish quickly
# v0.0.1: Initial

RULES = AutoGridRules(sheet_max_width=1920, sheet_max_height=1080, margin=5, header_height=60, gap_width=5, gap_height=5,
                      max_seconds_between_frames=60, fewest_rows_square=3, most_rows_square=9)
WIDE = 16 / 9
NOMACS = AutoGridRules(sheet_max_width=2560, sheet_max_height=1290, margin=5, header_height=71, gap_width=5, gap_height=5,
                       max_seconds_between_frames=60, fewest_rows_square=3, most_rows_square=9)


def test_a_twenty_minute_wide_video_gets_five_by_four() -> None:
    # decision D-003: the grid is the result of the calculation
    grid = automatic_grid(20 * 60, WIDE, RULES)
    assert (grid.columns, grid.rows) == (5, 4)
    assert grid.thumbnail_width == 378 and grid.thumbnail_height == 212  # (1920 - 2*5 - 4*5) / 5 = 378; 378 * 9 / 16 = 212.6


@pytest.mark.parametrize(("minutes", "grid"), [(30, (6, 5)), (42, (7, 6))])
def test_longer_wide_videos_get_larger_grids_with_one_frame_a_minute(minutes: int, grid: tuple[int, int]) -> None:
    result = automatic_grid(minutes * 60, WIDE, RULES)
    assert (result.columns, result.rows) == grid


@pytest.mark.parametrize(("aspect", "grid"), [(16 / 9, (5, 4)), (10 / 16, (7, 2)), (9 / 16, (8, 2)), (4 / 3, (5, 3)), (3 / 4, (6, 2))])
def test_a_short_video_gets_the_smallest_grid_of_its_shape(aspect: float, grid: tuple[int, int]) -> None:
    # D-003: the fewest rows of a square video (3) times the square root of the shape: 4 rows for 16:9, 2 for 9:16
    result = automatic_grid(3 * 60 - 6, aspect, dataclasses.replace(NOMACS, sheet_max_height=1280))
    assert (result.columns, result.rows) == grid


def test_a_vertical_video_gets_a_wide_low_grid() -> None:
    grid = automatic_grid(20 * 60, 9 / 16, RULES)
    assert grid.columns > grid.rows
    assert grid.frames >= 20


def test_the_grid_is_filled_so_no_place_is_empty() -> None:
    # decision D-003: as many thumbnails as fit at the chosen size
    grid = automatic_grid(20 * 60, 9 / 16, RULES)
    width, height = sheet_size(grid, RULES)
    assert width + grid.thumbnail_width + RULES.gap_width > RULES.sheet_max_width
    assert height + grid.thumbnail_height + RULES.gap_height > RULES.sheet_max_height


def test_a_long_video_stops_at_the_most_rows_of_its_shape_and_its_frames_lie_further_apart() -> None:
    # D-003: the most rows of a square video (9) times the square root of the shape: 12 rows for 16:9
    grid = automatic_grid(10 * 3600, WIDE, RULES)
    assert grid.rows == 12 and grid.frames < 600


@pytest.mark.parametrize(("aspect", "grid"), [(16 / 9, (15, 12)), (4 / 3, (16, 10)), (9 / 16, (22, 6))])
def test_the_largest_grid_of_each_shape_has_tiles_of_about_the_same_area(aspect: float, grid: tuple[int, int]) -> None:
    # D-003: a 6-hour video of any shape stops at its most rows; the square root keeps the tile area about equal (165 x 92, 110 x 195)
    result = automatic_grid(6 * 3600, aspect, dataclasses.replace(NOMACS, sheet_max_height=1280))
    assert (result.columns, result.rows) == grid
    assert 12000 <= result.thumbnail_width * result.thumbnail_height <= 22000


@pytest.mark.parametrize(("square_rows", "aspect", "rows"), [(3, 16 / 9, 4), (3, 9 / 16, 2), (3, 4 / 3, 3), (3, 1.0, 3), (9, 16 / 9, 12),
                                                             (9, 9 / 16, 6), (3, 3 / 4, 2), (3, 21 / 9, 4), (1, 0.01, 1)])
def test_the_rows_of_a_shape_are_the_square_rows_times_the_root_of_the_shape(square_rows: int, aspect: float, rows: int) -> None:
    # D-003: one profile for every shape, rounded down (3:4 gives 2.6, so 2 rows); exactly 4 and 12 for 16:9; at least one row
    assert rows_for_shape(square_rows, aspect) == rows


def test_the_sheet_is_as_large_as_its_content() -> None:
    # decision D-006
    grid = automatic_grid(20 * 60, WIDE, RULES)
    assert sheet_size(grid, RULES) == (2 * 5 + 5 * 378 + 4 * 5, 2 * 5 + 60 + 4 * 212 + 3 * 5)


def test_frames_needed_is_one_a_minute_and_at_least_one() -> None:
    assert frames_needed(61 * 60 + 1, RULES) == 62
    assert frames_needed(0, RULES) == 1


@pytest.mark.parametrize("rules", [dataclasses.replace(RULES, margin=1000), dataclasses.replace(RULES, header_height=1100),
                                   dataclasses.replace(RULES, max_seconds_between_frames=0), dataclasses.replace(RULES, gap_width=-1),
                                   dataclasses.replace(RULES, max_seconds_between_frames=float("nan")),
                                   dataclasses.replace(RULES, fewest_rows_square=0), dataclasses.replace(RULES, most_rows_square=2)])
def test_a_profile_without_room_gives_an_error(rules: AutoGridRules) -> None:
    with pytest.raises(GridError):
        automatic_grid(600, WIDE, rules)


@pytest.mark.parametrize("aspect", [0.0, -1.0, float("nan"), float("inf")])
def test_an_unknown_shape_gives_an_error(aspect: float) -> None:
    with pytest.raises(GridError):
        automatic_grid(600, aspect, RULES)


def test_absurd_frame_counts_finish_quickly() -> None:
    # a profile value could make the search run for minutes
    started = time.monotonic()
    grid = automatic_grid(3600, WIDE, dataclasses.replace(RULES, fewest_rows_square=10**9, most_rows_square=10**9))  # a billion rows
    also = automatic_grid(3600, WIDE, dataclasses.replace(RULES, max_seconds_between_frames=0.0001, most_rows_square=10**9))
    assert time.monotonic() - started < 2
    assert grid.thumbnail_width >= 1 and also.thumbnail_width >= 1  # the most rows that still hold a 1-pixel tile


@pytest.mark.parametrize(("frames", "grid"), [(20, (5, 4)), (30, (6, 5)), (42, (7, 6)), (63, (9, 7)), (80, (10, 8)), (99, (11, 9)),
                                              (120, (12, 10)), (154, (14, 11)), (180, (15, 12))])
def test_the_owners_grids_in_the_picture_area_of_his_viewer(frames: int, grid: tuple[int, int]) -> None:
    # D-003: row by row, the thumbnails fill the height, the columns that fit are rounded up from a quarter of a tile left over
    result = automatic_grid((frames - 0.5) * 60, WIDE, NOMACS)
    assert (result.columns, result.rows) == grid


def test_each_row_count_has_one_grid_and_the_next_row_adds_places() -> None:
    # D-003: every next step has one row more; the columns follow from the rows
    places = [grid_of_rows(rows, WIDE, NOMACS).frames for rows in range(1, 13)]
    assert places == sorted(places) and len(set(places)) == len(places)
    fifty_six = automatic_grid(55.5 * 60, WIDE, NOMACS)
    assert (fifty_six.columns, fifty_six.rows) == (9, 7)  # 56 frames: the 7-row grid, never 8x7


@pytest.mark.parametrize(("percent", "columns"), [(0, 9), (39, 9), (40, 8), (100, 8)])
def test_the_extra_column_comes_from_the_share_of_a_tile_left_over(percent: int, columns: int) -> None:
    # D-003, OR-2: with 7 rows 8.39 tiles fit across; 0.39 left over gives a column more from 39% down, none from 40% up
    assert grid_of_rows(7, WIDE, dataclasses.replace(NOMACS, extra_column_percent=percent)).columns == columns


def test_a_short_portrait_video_gets_a_wide_low_grid() -> None:
    # D-003: 10 frames of a 9:16 video: one row holds 4, two rows hold 8x2
    grid = automatic_grid(594, 9 / 16, NOMACS)
    assert (grid.columns, grid.rows) == (8, 2)


def test_an_enormous_sheet_with_no_gaps_is_quick() -> None:
    started = time.monotonic()
    huge = AutoGridRules(2**31 - 1, 2**31 - 1, 0, 0, 0, 0, 0.001, fewest_rows_square=1, most_rows_square=10**9)
    automatic_grid(1_000_000, WIDE, huge)
    assert time.monotonic() - started < 2

