import pytest

from chrono_thumbnails.core.combine import Packing, pack, pack_size, packs

# --- Version ------------------------------------------------------------
__version__ = "test_combine.py 0.0.65"

# --- Version history ----------------------------------------------------
# v0.0.65: The sheets are stacked in one column (D-027)
# v0.0.61: Initial: the packs and the places of the combined picture (D-027)


@pytest.mark.parametrize(("text", "expected"), [("All", None), (" all ", None), ("1", 1), ("12", 12)])
def test_in_pack_is_all_or_a_number_of_sheets(text: str, expected: int | None) -> None:
    assert pack_size(text) == expected


@pytest.mark.parametrize("text", ["", "0", "-2", "2.5", "two", "1e3"])
def test_another_in_pack_fails_with_a_message(text: str) -> None:
    # OR-4: a bad value fails the combined picture only, with a message naming the option
    with pytest.raises(ValueError, match="Sheets per picture must be All or a whole number"):
        pack_size(text)


def test_the_sheets_go_in_packs_in_their_order() -> None:
    assert packs([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert packs([1, 2, 3], None) == [[1, 2, 3]]
    assert packs([1, 2, 3], 7) == [[1, 2, 3]]
    assert packs([], None) == []


def test_horizontally_puts_the_sheets_in_one_row_with_their_tops_lined_up() -> None:
    assert pack([(100, 50), (30, 80), (10, 10)], True) == Packing(140, 80, [(0, 0), (100, 0), (130, 0)])


def test_otherwise_the_sheets_are_stacked_in_one_column() -> None:
    # D-027: the reference program stacks the sheets one under the other, whatever their sizes
    assert pack([(200, 100)] * 4, False) == Packing(200, 400, [(0, 0), (0, 100), (0, 200), (0, 300)])
    assert pack([(10, 10)] * 9, False) == Packing(10, 90, [(0, number * 10) for number in range(9)])
    assert pack([(300, 100)], False) == Packing(300, 100, [(0, 0)])
    assert pack([], False) == Packing(0, 0, [])


def test_a_column_is_as_wide_as_its_widest_sheet() -> None:
    packing = pack([(20, 10), (50, 30), (20, 10)], False)
    assert packing == Packing(50, 50, [(0, 0), (0, 10), (0, 40)])
