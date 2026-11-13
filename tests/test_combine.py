import pytest

from chrono_thumbnails.core.combine import Packing, pack, pack_size, packs

# --- Version ------------------------------------------------------------
__version__ = "test_combine.py 0.0.61"

# --- Version history ----------------------------------------------------
# v0.0.61: Initial: the packs and the places of the combined picture (D-027)


@pytest.mark.parametrize(("text", "expected"), [("All", None), (" all ", None), ("1", 1), ("12", 12)])
def test_in_pack_is_all_or_a_number_of_sheets(text: str, expected: int | None) -> None:
    assert pack_size(text) == expected


@pytest.mark.parametrize("text", ["", "0", "-2", "2.5", "two", "1e3"])
def test_another_in_pack_fails_with_a_message(text: str) -> None:
    # OR-4: a bad value fails the combined picture only, with a message naming the option
    with pytest.raises(ValueError, match="Combine in pack must be All or a whole number"):
        pack_size(text)


def test_the_sheets_go_in_packs_in_their_order() -> None:
    assert packs([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert packs([1, 2, 3], None) == [[1, 2, 3]]
    assert packs([1, 2, 3], 7) == [[1, 2, 3]]
    assert packs([], None) == []


def test_horizontally_puts_the_sheets_in_one_row_with_their_tops_lined_up() -> None:
    assert pack([(100, 50), (30, 80), (10, 10)], True) == Packing(140, 80, [(0, 0), (100, 0), (130, 0)])


def test_otherwise_the_picture_comes_closest_to_a_square() -> None:
    # D-027: four equal sheets of 2:1 give 1 column of 4 (2:4 = 1:2), 2 of 2 (4:2) or 4 of 1 (8:1): 1 column and 2 columns are as
    # far from a square, the fewer columns win; nine square sheets give 3 by 3
    assert pack([(200, 100)] * 4, False) == Packing(200, 400, [(0, 0), (0, 100), (0, 200), (0, 300)])
    assert pack([(10, 10)] * 9, False).width == 30 and pack([(10, 10)] * 9, False).height == 30
    assert pack([(300, 100)], False) == Packing(300, 100, [(0, 0)])
    assert pack([], False) == Packing(0, 0, [])


def test_rows_are_as_high_as_their_highest_sheet() -> None:
    packing = pack([(20, 10), (20, 30), (20, 10), (20, 10)], False)  # 2 columns give 40 x 40, a square
    assert packing == Packing(40, 40, [(0, 0), (20, 0), (0, 30), (20, 30)])
