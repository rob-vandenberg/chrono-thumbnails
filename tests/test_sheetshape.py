from chrono_thumbnails.core.sheetshape import CUT_SHARE, Corners, cut_size, tile_corners

# --- Version ------------------------------------------------------------
__version__ = "test_sheetshape.py 0.0.70"

# --- Version history ----------------------------------------------------
# v0.0.70: Initial: the six corner templates of the reference program (D-025)


def test_a_cut_corner_gives_two_points_instead_of_one() -> None:
    # D-025: a straight cut, a fifth of the tile's height, clockwise from the top left
    assert cut_size(50) == 10 and CUT_SHARE == 0.2
    assert tile_corners(0, 0, 100, 50, None) == [(0, 0), (100, 0), (100, 50), (0, 50)]
    assert tile_corners(0, 0, 100, 50, Corners.TOP_LEFT) == [(10, 0), (100, 0), (100, 50), (0, 50), (0, 10)]
    assert tile_corners(0, 0, 100, 50, Corners.TOP_RIGHT) == [(0, 0), (90, 0), (100, 10), (100, 50), (0, 50)]
    assert tile_corners(0, 0, 100, 50, Corners.BOTTOM_RIGHT) == [(0, 0), (100, 0), (100, 40), (90, 50), (0, 50)]
    assert tile_corners(0, 0, 100, 50, Corners.BOTTOM_LEFT) == [(0, 0), (100, 0), (100, 50), (10, 50), (0, 40)]


def test_two_opposite_corners_are_cut_together() -> None:
    assert tile_corners(0, 0, 100, 50, Corners.TOP_LEFT_BOTTOM_RIGHT) == [(10, 0), (100, 0), (100, 40), (90, 50), (0, 50), (0, 10)]
    assert tile_corners(0, 0, 100, 50, Corners.TOP_RIGHT_BOTTOM_LEFT) == [(0, 0), (90, 0), (100, 10), (100, 50), (10, 50), (0, 40)]


def test_a_tile_too_small_for_the_cut_is_never_turned_inside_out() -> None:
    # OR-4: an odd size never gives a broken shape
    points = tile_corners(0, 0, 4, 100, Corners.TOP_LEFT)
    assert points[0] == (2, 0) and points[-1] == (0, 2)  # the cut is never wider than half the tile
    assert tile_corners(5, 7, 0, 0, Corners.TOP_LEFT) == [(5, 7), (5, 7), (5, 7), (5, 7)]
