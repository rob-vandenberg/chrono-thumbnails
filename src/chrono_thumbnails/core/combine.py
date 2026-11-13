"""Combine all files into one picture (decision D-027): the sheets of a run side by side in one picture, in packs of so many
sheets. Pure: it works out the places of the sheets; ui/combine.py reads the sheets and draws them."""
import math
from dataclasses import dataclass

# --- Version ------------------------------------------------------------
__version__ = "combine.py 0.0.61"

# --- Version history ----------------------------------------------------
# v0.0.61: Initial: the packs, and the sheets in one row or as close to a square as they come (D-027)

ALL: str = "All"  # in pack: every sheet of the run in one picture


@dataclass(frozen=True)
class Packing:
    width: int
    height: int
    places: list[tuple[int, int]]  # the top left corner of each sheet, in the order of the sheets


def pack_size(text: str) -> int | None:
    """The sheets per picture of "in pack": None for All, else a whole number of 1 or more. Raises ValueError for anything else."""
    stripped = text.strip()
    if stripped.casefold() == ALL.casefold():
        return None
    if not stripped.isdigit() or int(stripped) < 1:
        raise ValueError(f"Combine in pack must be {ALL} or a whole number of sheets of 1 or more, not \"{text}\"")
    return int(stripped)


def packs[T](items: list[T], size: int | None) -> list[list[T]]:
    """The items in packs of `size`, the last one holding the rest; one pack of all for None; none for no items."""
    if not items:
        return []
    step = len(items) if size is None else size
    return [items[start:start + step] for start in range(0, len(items), step)]


def _in_rows(sizes: list[tuple[int, int]], columns: int) -> Packing:
    """The sheets left to right in rows of `columns`, each row as high as its highest sheet, tops lined up."""
    places: list[tuple[int, int]] = []
    width = top = 0
    for start in range(0, len(sizes), columns):
        row = sizes[start:start + columns]
        left = 0
        for sheet_width, _ in row:
            places.append((left, top))
            left += sheet_width
        width = max(width, left)
        top += max(sheet_height for _, sheet_height in row)
    return Packing(width, top, places)


def pack(sizes: list[tuple[int, int]], horizontally: bool) -> Packing:
    """The places of sheets of these sizes (width, height) in one picture: Horizontally all in one row; otherwise in the number
    of columns that makes the picture closest to a square, the fewest columns when two come as close."""
    if not sizes:
        return Packing(0, 0, [])
    if horizontally:
        return _in_rows(sizes, len(sizes))
    best = _in_rows(sizes, 1)
    for columns in range(2, len(sizes) + 1):
        packing = _in_rows(sizes, columns)
        if abs(math.log(packing.width / packing.height)) < abs(math.log(best.width / best.height)):
            best = packing
    return best
