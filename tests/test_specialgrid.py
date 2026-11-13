import pytest

from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, GridError, sheet_size
from chrono_thumbnails.core.specialgrid import (PRESETS, Place, SpecialLayout, Tile, check_layout, layout_picture, parse_layout,
                                                special_grid, tile_places)

# --- Version ------------------------------------------------------------
__version__ = "test_specialgrid.py 0.0.57"

# --- Version history ----------------------------------------------------
# v0.0.57: Initial: the presets, the Construction Set's picture text, bad layouts and the size of the sheet (D-023)

SHEET = AutoGridRules(sheet_max_width=1920, sheet_max_height=1080, margin=5, header_height=60, gap_width=5, gap_height=5,
                      max_seconds_between_frames=60, fewest_rows_square=3, most_rows_square=9)

# The presets as the owner's screenshot of the reference program's Special Matrix window shows them, 1 to 30: # a small tile,
# a letter a large tile of 2 x 2 cells, . an empty cell, / the end of a row.
SCREENSHOT = ["AA/AA/##/##", "AA/AA/##/##/##", "AABB/AABB/####/####", "AABB/AABB/####/####/####", "AABB/AABB/####/####/####/####",
              "AABB/AABB/####/####/CCDD/CCDD", "AABB/AABB/####/####/####/CCDD/CCDD", "AA##/AA##", "AA##/AA##/####",
              "AA##/AA##/####/####", "AA##/AA##/BB##/BB##", "AA###/AA###/BB###/BB###", "AA###/AA###/BB###/BB###/CC###/CC###",
              "AABBCC/AABBCC/######/######", "AABBCC/AABBCC/######/######/######", "AABBCC/AABBCC/######/######/######/######",
              "AABBCC/AABBCC/######/DDEEFF/DDEEFF", "AABBCC/AABBCC/######/######/DDEEFF/DDEEFF", "AA##/AABB/##BB",
              "####/AA##/AABB/##BB/####", "####/####/AABB/AABB/####/####", "######/######/AABBCC/AABBCC/######/######",
              "####/AABB/AABB/####/CCDD/CCDD/####", "######/AABBCC/AABBCC/######/DDEEFF/DDEEFF/######", ".###/#AA#/#AA#/###.",
              "####/#AA#/#AA#/####", "####/#AA#/#AA#/#BB#/#BB#/####", "..####/###AA#/#BBAA#/#BB###/####..", "AA##/AA##/##BB/##BB",
              "AA####/AA####/##BB##/##BB##/####CC/####CC"]


def test_the_presets_are_those_of_the_reference_program() -> None:
    # D-023: thirty presets, each a row of the table, each one valid
    assert len(PRESETS) == len(SCREENSHOT) == 30
    for number, (picture, preset) in enumerate(zip(SCREENSHOT, PRESETS), 1):
        check_layout(preset)
        assert parse_layout(picture) == preset, f"preset {number}"
        assert parse_layout(layout_picture(preset)) == preset, f"preset {number}"


def test_a_picture_text_becomes_tiles_in_reading_order() -> None:
    # D-023: # a small tile, a letter's rectangle a larger tile, . empty; spaces left out; new line or / ends a row
    layout = parse_layout("AA#\nAA.\n# BB/  .BB")
    assert layout == SpecialLayout(3, 4, (Tile(0, 0, 2, 2), Tile(2, 0, 1, 1), Tile(0, 2, 1, 1), Tile(1, 2, 2, 2)))
    assert parse_layout("\n....\n.##.\n....\n") == SpecialLayout(2, 1, (Tile(0, 0, 1, 1), Tile(1, 0, 1, 1)))  # D-006: never padded
    assert parse_layout("AB/AB") == SpecialLayout(2, 2, (Tile(0, 0, 1, 2), Tile(1, 0, 1, 2)))
    assert parse_layout("A.A") == SpecialLayout(3, 1, (Tile(0, 0, 1, 1), Tile(2, 0, 1, 1)))  # a letter may come back apart


def test_the_shape_of_the_l_is_named() -> None:
    with pytest.raises(GridError, match="\"A\" from column 2, row 1 do not fill a rectangle"):
        parse_layout(".A/AA")


@pytest.mark.parametrize(("text", "message"), [("", "no tiles"), ("...\n. .", "no tiles"), ("AA/A.", "do not fill a rectangle"),
                                               ("AAA/A.A/AAA", "do not fill a rectangle")])
def test_a_layout_text_that_cannot_be_read_is_named(text: str, message: str) -> None:
    # OR-4: a bad text fails with a message, never a crash
    with pytest.raises(GridError, match=message):
        parse_layout(text)


@pytest.mark.parametrize(("layout", "message"), [
    (SpecialLayout(2, 2, ()), "no tiles"),
    (SpecialLayout(0, 2, (Tile(0, 0, 1, 1),)), "no cells"),
    (SpecialLayout(2, 2, (Tile(0, 0, 2, 2), Tile(1, 1, 1, 1))), "tile 2 .* overlaps tile 1"),
    (SpecialLayout(2, 2, (Tile(1, 0, 2, 1),)), "outside the grid of 2 x 2 cells"),
    (SpecialLayout(2, 2, (Tile(-1, 0, 1, 1),)), "outside the grid"),
    (SpecialLayout(2, 2, (Tile(0, 0, 0, 1),)), "has no cells"),
])
def test_overlapping_tiles_and_tiles_outside_the_grid_are_named(layout: SpecialLayout, message: str) -> None:
    with pytest.raises(GridError, match=message):
        check_layout(layout)
    with pytest.raises(GridError, match=message):
        special_grid(1920, 1080, layout, SHEET)


def test_the_cells_have_the_video_shape_and_the_sheet_fits_trimmed() -> None:
    # D-023: the largest cell at the video's shape whose sheet fits the largest sheet width and height; D-006: never padded
    grid = special_grid(1920, 1080, PRESETS[0], SHEET)
    assert grid == Grid(2, 4, 442, 248)  # height: (1080 - 10 - 60 - 15) / 4 = 248.75, x 16/9 = 442.2; 442 x 9/16 = 248.6
    assert sheet_size(grid, SHEET) == (899, 1077)  # 10 + 2*442 + 5; 10 + 60 + 4*248 + 15
    wide = special_grid(1920, 1080, PRESETS[13], SHEET)  # 6 x 4 cells: the width decides
    assert wide == Grid(6, 4, 314, 176)  # (1910 - 25) / 6 = 314.2; 314 x 9/16 = 176.6
    width, height = sheet_size(wide, SHEET)
    assert width <= 1920 and height <= 1080


def test_a_large_tile_spans_its_cells_and_the_gaps_between_them() -> None:
    grid = Grid(2, 4, 442, 248)
    assert tile_places(grid, PRESETS[0], 5, 5) == [Place(0, 0, 889, 501), Place(0, 506, 442, 248), Place(447, 506, 442, 248),
                                                   Place(0, 759, 442, 248), Place(447, 759, 442, 248)]


def test_the_frames_follow_the_top_left_corners_row_by_row() -> None:
    layout = SpecialLayout(2, 2, (Tile(1, 0, 1, 1), Tile(0, 1, 1, 1), Tile(0, 0, 1, 1)))
    assert tile_places(Grid(2, 2, 10, 10), layout, 0, 0) == [Place(0, 0, 10, 10), Place(10, 0, 10, 10), Place(0, 10, 10, 10)]


def test_without_a_layout_every_cell_is_a_place_row_by_row() -> None:
    # the Automatic and Simple matrix keep their places
    assert tile_places(Grid(2, 2, 10, 6), None, 3, 4) == [Place(0, 0, 10, 6), Place(13, 0, 10, 6), Place(0, 10, 10, 6), Place(13, 10, 10, 6)]


@pytest.mark.parametrize(("size", "sheet", "message"), [
    ((0, 1080), SHEET, "size of the video is unknown"),
    ((1920, 1080), AutoGridRules(1920, 1080, 5, 60, -1, 5, 60, 3, 9), "below zero"),
    ((1920, 1080), AutoGridRules(100, 100, 50, 0, 5, 5, 60, 3, 9), "leave no room"),
    ((1920, 1080), AutoGridRules(20, 20, 0, 0, 5, 5, 60, 3, 9), "does not fit"),
])
def test_a_profile_without_room_fails_with_a_message(size: tuple[int, int], sheet: AutoGridRules, message: str) -> None:
    # OR-4, D-007: no limit of the program's own, but a value that leaves no room is named
    with pytest.raises(GridError, match=message):
        special_grid(*size, PRESETS[15], sheet)
