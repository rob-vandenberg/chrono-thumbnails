import dataclasses
import time
from dataclasses import replace

import pytest

from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, GridError, sheet_size
from chrono_thumbnails.core.simplegrid import SimpleGridRules, TileHeight, is_wide, simple_grid, tile_height_option

# --- Version ------------------------------------------------------------
__version__ = "test_simplegrid.py 0.0.67"

# --- Version history ----------------------------------------------------
# v0.0.67: Fit Screen with Use Specific timestep fits the width only (D-022)
# v0.0.56: Initial: the Simple matrix, its height options and the Non-16:9 Adjustments (D-022)

SHEET = AutoGridRules(sheet_max_width=1920, sheet_max_height=1080, margin=5, header_height=60, gap_width=5, gap_height=5,
                      max_seconds_between_frames=60, fewest_rows_square=3, most_rows_square=9)
AUTO = SimpleGridRules(columns=8, rows=7, tile_width=278, auto_height=True, fit_screen=False, as_original=False, force_16_9=False)


def test_fit_screen_with_a_specific_timestep_fits_the_width_only() -> None:
    # D-022 (0.0.67): the reference program lets the height of the sheet run free then
    sheet = AutoGridRules(1000, 200, 0, 0, 0, 0, 60, 3, 9, 25)
    simple = SimpleGridRules(4, 4, 100, False, True, False, False)
    fitted = simple_grid(160, 90, simple, sheet)
    assert fitted.thumbnail_width * 4 <= 1000 and fitted.thumbnail_height * 4 <= 200  # the whole sheet fits
    stepped = simple_grid(160, 90, replace(simple, stepped=True), sheet)
    assert stepped.thumbnail_width == 250 and stepped.thumbnail_height == 140  # the width is filled, the height is free
    assert stepped.thumbnail_height * 4 > 200


def test_auto_height_takes_the_tile_height_from_the_video_shape_and_the_sheet_is_trimmed() -> None:
    # D-022: X by Y tiles of the Tile Width; D-006: the sheet is as large as its content
    grid = simple_grid(1920, 1080, AUTO, SHEET)
    assert grid == Grid(8, 7, 278, 156)  # 278 * 1080 / 1920 = 156.4, rounded down
    assert sheet_size(grid, SHEET) == (2269, 1192)  # 2*5 + 8*278 + 7*5; 2*5 + 60 + 7*156 + 6*5
    assert simple_grid(640, 480, AUTO, SHEET) == Grid(8, 7, 278, 208)  # 4:3: 278 * 3 / 4 = 208.5


def test_force_16_9_makes_every_tile_16_9() -> None:
    assert simple_grid(640, 480, dataclasses.replace(AUTO, force_16_9=True), SHEET) == Grid(8, 7, 278, 156)


def test_as_original_takes_the_video_size_and_ignores_the_tile_width() -> None:
    assert simple_grid(640, 480, dataclasses.replace(AUTO, as_original=True, tile_width=0), SHEET) == Grid(8, 7, 640, 480)


def test_fit_screen_makes_the_largest_tiles_whose_sheet_fits_the_largest_sheet_size() -> None:
    grid = simple_grid(1920, 1080, dataclasses.replace(AUTO, fit_screen=True), SHEET)
    assert grid == Grid(8, 7, 234, 131)  # (1910 - 7*5) / 8 = 234.4 across; the height (1010 - 6*5) / 7 = 140 allows 248
    width, height = sheet_size(grid, SHEET)
    assert (width, height) == (1917, 1017) and width <= 1920 and height <= 1080


@pytest.mark.parametrize(("on", "expected"), [
    ({"as_original": True, "fit_screen": True, "force_16_9": True}, TileHeight.AS_ORIGINAL),
    ({"fit_screen": True, "force_16_9": True}, TileHeight.FIT_SCREEN),
    ({"force_16_9": True}, TileHeight.FORCE_16_9),
    ({}, TileHeight.AUTO),
    ({"auto_height": False}, TileHeight.TYPED),
])
def test_the_height_options_count_in_their_order(on: dict[str, bool], expected: TileHeight) -> None:
    # D-022 (0.0.68): As Original, then Fit Screen, then Force 16:9, then Auto Height; none on is the Tile Height as typed
    assert tile_height_option(dataclasses.replace(AUTO, **on)) is expected


def test_the_typed_tile_height_makes_the_tile_when_no_height_option_is_on() -> None:
    # D-022 item 2.5 (0.0.68): the tile is the Tile Width by the Tile Height, and the frame is stretched to it
    sheet = AutoGridRules(1920, 1080, 0, 0, 0, 0, 60, 3, 9, 25)
    typed = dataclasses.replace(AUTO, auto_height=False, tile_width=200, tile_height=50)
    assert simple_grid(160, 90, typed, sheet) == Grid(typed.columns, typed.rows, 200, 50)
    shaped = dataclasses.replace(typed, auto_height=True)
    assert simple_grid(160, 90, shaped, sheet).thumbnail_height == 112  # Auto Height takes the video's shape again
    assert simple_grid(90, 160, dataclasses.replace(typed, swap_for_vertical=True), sheet) == Grid(
        typed.columns, typed.rows, 50, 200)  # a vertical video swaps the two, as Swap says


def test_swap_uses_the_tile_width_as_the_height_of_a_vertical_video() -> None:
    # D-022: Non-16:9 Adjustments, "Tile Width 400 gives 224x400 instead of 400x224"
    swap = dataclasses.replace(AUTO, tile_width=400, swap_for_vertical=True)
    assert simple_grid(1080, 1920, swap, SHEET) == Grid(8, 7, 225, 400)  # 400 * 9 / 16
    assert simple_grid(1080, 1920, dataclasses.replace(swap, swap_for_vertical=False), SHEET) == Grid(8, 7, 400, 711)
    assert simple_grid(1080, 1920, dataclasses.replace(swap, force_16_9=True), SHEET) == Grid(8, 7, 225, 400)
    assert simple_grid(1920, 1080, swap, SHEET) == Grid(8, 7, 400, 225)  # a wide video is not swapped


def test_fit_screen_shape_lays_the_tiles_out_closest_to_the_screen_shape() -> None:
    # D-022: 8x7 tiles of 278x208 (4:3) give a sheet of 2269 x 1556 (1.46); 9x7 gives 2552 x 1556 (1.64), closest to 1920 x 1080 (1.78)
    shaped = dataclasses.replace(AUTO, fit_screen_shape=True)
    assert simple_grid(640, 480, shaped, SHEET) == Grid(9, 7, 278, 208)
    assert simple_grid(1920, 1080, shaped, SHEET) == Grid(8, 7, 278, 156)  # a 16:9 video keeps its X and Y
    assert simple_grid(640, 480, dataclasses.replace(shaped, force_16_9=True), SHEET) == Grid(8, 7, 278, 156)  # only with Auto Height
    tall = simple_grid(1080, 1920, dataclasses.replace(shaped, swap_for_vertical=True), SHEET)
    assert tall.frames >= 56 and tall.columns > 8  # a vertical video gets more columns and fewer rows


def test_only_a_video_close_to_16_9_counts_as_16_9() -> None:
    assert is_wide(1920, 1080) and is_wide(854, 480) and is_wide(1366, 768)
    assert not is_wide(640, 480) and not is_wide(1080, 1920)


@pytest.mark.parametrize(("simple", "sheet", "size"), [
    (dataclasses.replace(AUTO, columns=0), SHEET, (1920, 1080)),
    (dataclasses.replace(AUTO, rows=-1), SHEET, (1920, 1080)),
    (dataclasses.replace(AUTO, tile_width=0), SHEET, (1920, 1080)),
    (dataclasses.replace(AUTO, tile_width=1), SHEET, (1920, 1080)),  # 1 x 0.56: less than 1 pixel high
    (dataclasses.replace(AUTO, columns=10000, fit_screen=True), SHEET, (1920, 1080)),
    (AUTO, dataclasses.replace(SHEET, gap_width=-1), (1920, 1080)),
    (dataclasses.replace(AUTO, fit_screen=True), dataclasses.replace(SHEET, margin=1000), (1920, 1080)),
    (dataclasses.replace(AUTO, fit_screen_shape=True), dataclasses.replace(SHEET, sheet_max_height=0), (640, 480)),
    (AUTO, SHEET, (0, 1080)),
])
def test_a_bad_value_gives_a_grid_error(simple: SimpleGridRules, sheet: AutoGridRules, size: tuple[int, int]) -> None:
    # owner rule OR-4: a bad value fails only that video, with a message
    with pytest.raises(GridError):
        simple_grid(size[0], size[1], simple, sheet)


def test_enormous_values_are_quick() -> None:
    # D-007: no limit of the program's own, so the screen's shape is found by halving
    start = time.monotonic()
    grid = simple_grid(640, 480, dataclasses.replace(AUTO, columns=10**12, rows=10**12, fit_screen_shape=True), SHEET)
    assert grid.frames >= 10**24 and time.monotonic() - start < 1
