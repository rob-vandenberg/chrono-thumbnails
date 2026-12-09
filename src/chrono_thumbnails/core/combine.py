"""Combine all files into one picture (decision D-027): the sheets of a run in one picture, stacked in one column or in one
row, in packs of so many sheets. Pure: it works out the places of the sheets; ui/combine.py reads the sheets and draws them."""
from dataclasses import dataclass
from chrono_thumbnails.core.language import N_, _

# --- Version ------------------------------------------------------------
__version__ = "combine.py 3.0.131"

# --- Version history ----------------------------------------------------
# v3.0.131: Sheets per picture also takes the word for All of the language in use (D-034)
# v2.0.123: Its messages name the labels the Settings window shows today
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.65: The sheets are stacked in one column, as in the reference program; Horizontally puts them in one row (D-027)
# v0.0.61: Initial: the packs, and the sheets in one row or as close to a square as they come (D-027)

ALL: str = "All"  # in pack: every sheet of the run in one picture; the word as stored, accepted in every language
ALL_SHOWN: str = N_("All")  # and the word of the language in use, accepted too (D-034)


@dataclass(frozen=True)
class Packing:
    width: int
    height: int
    places: list[tuple[int, int]]  # the top left corner of each sheet, in the order of the sheets


def pack_size(text: str) -> int | None:
    """The sheets per picture of "in pack": None for All, else a whole number of 1 or more. Raises ValueError for anything else."""
    stripped = text.strip()
    if stripped.casefold() in (ALL.casefold(), _(ALL_SHOWN).casefold()):
        return None
    if not stripped.isdigit() or int(stripped) < 1:
        raise ValueError(_('Sheets per picture must be {ALL} or a whole number of sheets of 1 or more, not "{text}"').format(ALL=_(ALL_SHOWN), text=text))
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
    """The places of sheets of these sizes (width, height) in one picture: one under the other in a single column, as the
    reference program does, or all in one row with Horizontally (D-027)."""
    if not sizes:
        return Packing(0, 0, [])
    return _in_rows(sizes, len(sizes) if horizontally else 1)
