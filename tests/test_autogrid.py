import dataclasses
import math
import time

import pytest

from chrono_thumbnails.core.autogrid import AutoGridRules, GridError, automatic_grid, best_grid, frames_needed, sheet_size

# --- Version ------------------------------------------------------------
__version__ = "test_autogrid.py 0.0.4"

# --- Version history ----------------------------------------------------
# v0.0.4: The project is called Chrono Thumbnails
# v0.0.3: The quick search matches the full search; an enormous sheet is quick
# v0.0.2: Absurd frame counts finish quickly
# v0.0.1: Initial

RULES = AutoGridRules(sheet_max_width=1920, sheet_max_height=1080, margin=5, header_height=60, gap_width=5, gap_height=5,
                      max_seconds_between_frames=60, smallest_frame_count=20, smallest_thumbnail_width=162, smallest_thumbnail_height=92)
WIDE = 16 / 9


def test_a_twenty_minute_wide_video_gets_five_by_four() -> None:
    # decision D-003: the grid is the result of the calculation
    grid = automatic_grid(20 * 60, WIDE, RULES)
    assert (grid.columns, grid.rows) == (5, 4)
    assert grid.thumbnail_width == 378 and grid.thumbnail_height == 212  # (1920 - 2*5 - 4*5) / 5 = 378; 378 * 9 / 16 = 212.6


@pytest.mark.parametrize(("minutes", "grid"), [(30, (6, 5)), (42, (7, 6))])
def test_longer_wide_videos_get_larger_grids_with_one_frame_a_minute(minutes: int, grid: tuple[int, int]) -> None:
    result = automatic_grid(minutes * 60, WIDE, dataclasses.replace(RULES, smallest_thumbnail_width=1, smallest_thumbnail_height=1))
    assert (result.columns, result.rows) == grid


def test_a_short_video_still_gets_the_fewest_frames() -> None:
    assert automatic_grid(3 * 60, WIDE, RULES).frames >= 20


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


def test_a_long_video_stops_at_the_smallest_thumbnail_and_its_frames_lie_further_apart() -> None:
    grid = automatic_grid(10 * 3600, WIDE, RULES)
    assert grid.thumbnail_width >= 162 and grid.thumbnail_height >= 92
    assert grid.frames < 600


def test_the_sheet_is_as_large_as_its_content() -> None:
    # decision D-006
    grid = automatic_grid(20 * 60, WIDE, RULES)
    assert sheet_size(grid, RULES) == (2 * 5 + 5 * 378 + 4 * 5, 2 * 5 + 60 + 4 * 212 + 3 * 5)


def test_frames_needed_is_one_a_minute_and_at_least_the_fewest() -> None:
    assert frames_needed(61 * 60 + 1, RULES) == 62
    assert frames_needed(0, dataclasses.replace(RULES, smallest_frame_count=0)) == 1


@pytest.mark.parametrize("rules", [dataclasses.replace(RULES, margin=1000), dataclasses.replace(RULES, header_height=1100),
                                   dataclasses.replace(RULES, max_seconds_between_frames=0), dataclasses.replace(RULES, gap_width=-1),
                                   dataclasses.replace(RULES, max_seconds_between_frames=float("nan"))])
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
    grid = automatic_grid(3600, WIDE, dataclasses.replace(RULES, smallest_frame_count=10**9))
    also = automatic_grid(3600, WIDE, dataclasses.replace(RULES, max_seconds_between_frames=0.0001, smallest_thumbnail_width=1, smallest_thumbnail_height=1))
    assert time.monotonic() - started < 2
    assert grid.thumbnail_width >= 162 and also.thumbnail_width >= 1


def every_column_count(count: int, aspect: float, rules: AutoGridRules) -> tuple[int, int]:
    """The widest thumbnail when every number of columns is tried, the slow way: what best_grid must match."""
    width_of_space = rules.sheet_max_width - 2 * rules.margin
    height_of_space = rules.sheet_max_height - 2 * rules.margin - rules.header_height
    best = (0, 0)
    for columns in range(1, count + 1):
        rows = -(-count // columns)
        width = math.floor(min((width_of_space - (columns - 1) * rules.gap_width) / columns, (height_of_space - (rows - 1) * rules.gap_height) / rows * aspect))
        if width < 1 or math.floor(width / aspect) < 1:
            width = 0  # no thumbnail of at least 1 x 1 pixel fits
        if width > best[0]:
            best = (width, columns * rows)
        elif width == best[0] and width > 0 and columns * rows < best[1]:
            best = (width, columns * rows)
    return best


@pytest.mark.parametrize("aspect", [9 / 16, 4 / 3, 16 / 9, 2.39, 1.0])
def test_the_quick_search_finds_what_trying_every_column_count_finds(aspect: float) -> None:
    for count in range(1, 400):
        grid = best_grid(count, aspect, RULES)
        assert (grid.thumbnail_width, grid.frames if grid.thumbnail_width else every_column_count(count, aspect, RULES)[1]) == every_column_count(count, aspect, RULES)


def test_an_enormous_sheet_with_no_gaps_is_quick() -> None:
    started = time.monotonic()
    huge = AutoGridRules(2**31 - 1, 2**31 - 1, 0, 0, 0, 0, 0.001, 1, 1, 1)
    automatic_grid(1_000_000, WIDE, huge)
    assert time.monotonic() - started < 2
