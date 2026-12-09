"""The Special matrix (decision D-023): a layout of large and small tiles on a grid of cells. Every preset is a row of the table
PRESETS: the grid's columns and rows and every tile with its column, row, width and height in cells. The person's own sets, the
Construction Set and the three slots, are a picture in text that becomes the same kind of layout. One routine turns a layout into
the places on the sheet; a cell has the video's shape and the sheet fits the largest sheet width and height, trimmed (D-006).
Pure: no process is started here."""
import math
from dataclasses import dataclass

from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, GridError
from chrono_thumbnails.core.language import N_, _

# --- Version ------------------------------------------------------------
__version__ = "specialgrid.py 2.0.123"

# --- Version history ----------------------------------------------------
# v2.0.123: Its messages name the labels the Settings window shows today
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.58: The hover text of a set says the frames fill the tiles in the order of the Timeline Flow (D-024)
# v0.0.57: Initial: the 30 presets, the picture text of the Construction Set and the slots, the places of the tiles (D-023)

EMPTY_CELL: str = "."  # a cell without a tile
SMALL_TILE: str = "#"  # a tile of one cell; every # is a tile of its own
ROW_BREAK: str = "/"  # ends a row, as a new line does, so a layout fits on one line too
PICTURE_LETTERS: str = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"  # the larger tiles when a layout is shown as a picture

LAYOUT_HELP: str = N_("One line per row of cells: # is a small tile, . an empty cell, and a letter or digit "  # SMALL_TILE, EMPTY_CELL
                      "filling a rectangle of cells is one larger tile (AA over AA is a tile of 2 x 2 cells). / also ends a row; "  # ROW_BREAK
                      "spaces are left out. The frames fill the tiles in the order of the Order setting (Moments)")


@dataclass(frozen=True)
class Tile:
    column: int  # the cell of its top left corner, counted from 0
    row: int
    width: int  # in cells
    height: int


@dataclass(frozen=True)
class SpecialLayout:
    columns: int  # the grid's cells across and down
    rows: int
    tiles: tuple[Tile, ...]  # in reading order: the first frame goes to the first tile


@dataclass(frozen=True)
class Place:
    """Where a picture goes, in pixels from the top left corner of the thumbnails."""
    left: int
    top: int
    width: int
    height: int


def _layout(columns: int, rows: int, *tiles: tuple[int, int, int, int]) -> SpecialLayout:
    return SpecialLayout(columns, rows, tuple(Tile(*tile) for tile in tiles))


# The presets of the reference program's Special Matrix window, numbered 1 to 30 as there; a large tile is 2 x 2 cells.
# Each row: the grid's columns and rows, then every tile as (column, row, width, height), in reading order.
PRESETS: tuple[SpecialLayout, ...] = (
    _layout(2, 4, (0, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1)),
    _layout(2, 5, (0, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1), (0, 4, 1, 1), (1, 4, 1, 1)),
    _layout(4, 4, (0, 0, 2, 2), (2, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1),
            (2, 3, 1, 1), (3, 3, 1, 1)),
    _layout(4, 5, (0, 0, 2, 2), (2, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1),
            (2, 3, 1, 1), (3, 3, 1, 1), (0, 4, 1, 1), (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1)),
    _layout(4, 6, (0, 0, 2, 2), (2, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1),
            (2, 3, 1, 1), (3, 3, 1, 1), (0, 4, 1, 1), (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1), (0, 5, 1, 1), (1, 5, 1, 1),
            (2, 5, 1, 1), (3, 5, 1, 1)),
    _layout(4, 6, (0, 0, 2, 2), (2, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1),
            (2, 3, 1, 1), (3, 3, 1, 1), (0, 4, 2, 2), (2, 4, 2, 2)),
    _layout(4, 7, (0, 0, 2, 2), (2, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1),
            (2, 3, 1, 1), (3, 3, 1, 1), (0, 4, 1, 1), (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1), (0, 5, 2, 2), (2, 5, 2, 2)),
    _layout(4, 2, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1)),
    _layout(4, 3, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1),
            (3, 2, 1, 1)),
    _layout(4, 4, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1),
            (3, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1)),
    _layout(4, 4, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1), (0, 2, 2, 2), (2, 2, 1, 1), (3, 2, 1, 1),
            (2, 3, 1, 1), (3, 3, 1, 1)),
    _layout(5, 4, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (4, 0, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1), (4, 1, 1, 1), (0, 2, 2, 2),
            (2, 2, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1), (4, 3, 1, 1)),
    _layout(5, 6, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (4, 0, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1), (4, 1, 1, 1), (0, 2, 2, 2),
            (2, 2, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1), (4, 3, 1, 1), (0, 4, 2, 2), (2, 4, 1, 1),
            (3, 4, 1, 1), (4, 4, 1, 1), (2, 5, 1, 1), (3, 5, 1, 1), (4, 5, 1, 1)),
    _layout(6, 4, (0, 0, 2, 2), (2, 0, 2, 2), (4, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1),
            (5, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1), (4, 3, 1, 1), (5, 3, 1, 1)),
    _layout(6, 5, (0, 0, 2, 2), (2, 0, 2, 2), (4, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1),
            (5, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1), (4, 3, 1, 1), (5, 3, 1, 1), (0, 4, 1, 1),
            (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1), (4, 4, 1, 1), (5, 4, 1, 1)),
    _layout(6, 6, (0, 0, 2, 2), (2, 0, 2, 2), (4, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1),
            (5, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1), (4, 3, 1, 1), (5, 3, 1, 1), (0, 4, 1, 1),
            (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1), (4, 4, 1, 1), (5, 4, 1, 1), (0, 5, 1, 1), (1, 5, 1, 1), (2, 5, 1, 1),
            (3, 5, 1, 1), (4, 5, 1, 1), (5, 5, 1, 1)),
    _layout(6, 5, (0, 0, 2, 2), (2, 0, 2, 2), (4, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1),
            (5, 2, 1, 1), (0, 3, 2, 2), (2, 3, 2, 2), (4, 3, 2, 2)),
    _layout(6, 6, (0, 0, 2, 2), (2, 0, 2, 2), (4, 0, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1), (4, 2, 1, 1),
            (5, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1), (4, 3, 1, 1), (5, 3, 1, 1), (0, 4, 2, 2),
            (2, 4, 2, 2), (4, 4, 2, 2)),
    _layout(4, 3, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (2, 1, 2, 2), (0, 2, 1, 1), (1, 2, 1, 1)),
    _layout(4, 5, (0, 0, 1, 1), (1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1), (0, 1, 2, 2), (2, 1, 1, 1), (3, 1, 1, 1), (2, 2, 2, 2),
            (0, 3, 1, 1), (1, 3, 1, 1), (0, 4, 1, 1), (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1)),
    _layout(4, 6, (0, 0, 1, 1), (1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1), (0, 1, 1, 1), (1, 1, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1),
            (0, 2, 2, 2), (2, 2, 2, 2), (0, 4, 1, 1), (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1), (0, 5, 1, 1), (1, 5, 1, 1),
            (2, 5, 1, 1), (3, 5, 1, 1)),
    _layout(6, 6, (0, 0, 1, 1), (1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1), (4, 0, 1, 1), (5, 0, 1, 1), (0, 1, 1, 1), (1, 1, 1, 1),
            (2, 1, 1, 1), (3, 1, 1, 1), (4, 1, 1, 1), (5, 1, 1, 1), (0, 2, 2, 2), (2, 2, 2, 2), (4, 2, 2, 2), (0, 4, 1, 1),
            (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1), (4, 4, 1, 1), (5, 4, 1, 1), (0, 5, 1, 1), (1, 5, 1, 1), (2, 5, 1, 1),
            (3, 5, 1, 1), (4, 5, 1, 1), (5, 5, 1, 1)),
    _layout(4, 7, (0, 0, 1, 1), (1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1), (0, 1, 2, 2), (2, 1, 2, 2), (0, 3, 1, 1), (1, 3, 1, 1),
            (2, 3, 1, 1), (3, 3, 1, 1), (0, 4, 2, 2), (2, 4, 2, 2), (0, 6, 1, 1), (1, 6, 1, 1), (2, 6, 1, 1), (3, 6, 1, 1)),
    _layout(6, 7, (0, 0, 1, 1), (1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1), (4, 0, 1, 1), (5, 0, 1, 1), (0, 1, 2, 2), (2, 1, 2, 2),
            (4, 1, 2, 2), (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1), (4, 3, 1, 1), (5, 3, 1, 1), (0, 4, 2, 2),
            (2, 4, 2, 2), (4, 4, 2, 2), (0, 6, 1, 1), (1, 6, 1, 1), (2, 6, 1, 1), (3, 6, 1, 1), (4, 6, 1, 1), (5, 6, 1, 1)),
    _layout(4, 4, (1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1), (0, 1, 1, 1), (1, 1, 2, 2), (3, 1, 1, 1), (0, 2, 1, 1), (3, 2, 1, 1),
            (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1)),
    _layout(4, 4, (0, 0, 1, 1), (1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1), (0, 1, 1, 1), (1, 1, 2, 2), (3, 1, 1, 1), (0, 2, 1, 1),
            (3, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1)),
    _layout(4, 6, (0, 0, 1, 1), (1, 0, 1, 1), (2, 0, 1, 1), (3, 0, 1, 1), (0, 1, 1, 1), (1, 1, 2, 2), (3, 1, 1, 1), (0, 2, 1, 1),
            (3, 2, 1, 1), (0, 3, 1, 1), (1, 3, 2, 2), (3, 3, 1, 1), (0, 4, 1, 1), (3, 4, 1, 1), (0, 5, 1, 1), (1, 5, 1, 1),
            (2, 5, 1, 1), (3, 5, 1, 1)),
    _layout(6, 5, (2, 0, 1, 1), (3, 0, 1, 1), (4, 0, 1, 1), (5, 0, 1, 1), (0, 1, 1, 1), (1, 1, 1, 1), (2, 1, 1, 1), (3, 1, 2, 2),
            (5, 1, 1, 1), (0, 2, 1, 1), (1, 2, 2, 2), (5, 2, 1, 1), (0, 3, 1, 1), (3, 3, 1, 1), (4, 3, 1, 1), (5, 3, 1, 1),
            (0, 4, 1, 1), (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1)),
    _layout(4, 4, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 2, 2),
            (0, 3, 1, 1), (1, 3, 1, 1)),
    _layout(6, 6, (0, 0, 2, 2), (2, 0, 1, 1), (3, 0, 1, 1), (4, 0, 1, 1), (5, 0, 1, 1), (2, 1, 1, 1), (3, 1, 1, 1), (4, 1, 1, 1),
            (5, 1, 1, 1), (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 2, 2), (4, 2, 1, 1), (5, 2, 1, 1), (0, 3, 1, 1), (1, 3, 1, 1),
            (4, 3, 1, 1), (5, 3, 1, 1), (0, 4, 1, 1), (1, 4, 1, 1), (2, 4, 1, 1), (3, 4, 1, 1), (4, 4, 2, 2), (0, 5, 1, 1),
            (1, 5, 1, 1), (2, 5, 1, 1), (3, 5, 1, 1)),
)


def check_layout(layout: SpecialLayout) -> None:
    """Raises GridError, with the tile in the message, when the layout has no tiles, a tile lies outside the grid or two tiles
    overlap (OR-4)."""
    if layout.columns < 1 or layout.rows < 1:
        raise GridError(_("the layout's grid has no cells"))
    if not layout.tiles:
        raise GridError(_("the layout has no tiles"))
    taken: dict[tuple[int, int], int] = {}
    for number, tile in enumerate(layout.tiles, 1):
        name = _('tile {number} (column {column}, row {row}, {width} x {height} cells)').format(number=number, column=tile.column + 1, row=tile.row + 1, width=tile.width, height=tile.height)
        if tile.width < 1 or tile.height < 1:
            raise GridError(_('{name} has no cells').format(name=name))
        if tile.column < 0 or tile.row < 0 or tile.column + tile.width > layout.columns or tile.row + tile.height > layout.rows:
            raise GridError(_('{name} lies outside the grid of {columns} x {rows} cells').format(name=name, columns=layout.columns, rows=layout.rows))
        for column in range(tile.column, tile.column + tile.width):
            for row in range(tile.row, tile.row + tile.height):
                other = taken.setdefault((column, row), number)
                if other != number:
                    raise GridError(_('{name} overlaps tile {other}').format(name=name, other=other))


def parse_layout(text: str) -> SpecialLayout:
    """The layout of a picture in text (LAYOUT_HELP): one line per row of cells. Empty rows and columns at the edges are left out,
    so the sheet is never padded (D-006). Raises GridError when the text holds no tile or a letter does not fill a rectangle."""
    lines = [part.replace(" ", "").replace("\t", "") for part in text.replace(ROW_BREAK, "\n").splitlines()]
    cells: dict[tuple[int, int], str] = {(column, row): mark for row, line in enumerate(lines) for column, mark in enumerate(line)
                                         if mark != EMPTY_CELL}
    if not cells:
        raise GridError(_('the layout has no tiles: use {SMALL_TILE} for a small tile and letters for a larger one').format(SMALL_TILE=SMALL_TILE))
    first_column = min(column for column, _ in cells)
    first_row = min(row for _, row in cells)
    seen: set[tuple[int, int]] = set()
    tiles: list[Tile] = []
    for row in range(len(lines)):
        for column in range(len(lines[row])):
            mark = cells.get((column, row))
            if mark is None or (column, row) in seen:
                continue
            if mark == SMALL_TILE:
                seen.add((column, row))
                tiles.append(Tile(column - first_column, row - first_row, 1, 1))
                continue
            region = _region(cells, column, row)
            seen |= region
            width = max(c for c, _ in region) - column + 1  # the top left cell comes first in reading order
            height = max(r for _, r in region) - row + 1
            if len(region) != width * height or min(c for c, _ in region) != column:
                raise GridError(_('the cells of "{mark}" from column {column}, row {row} do not fill a rectangle').format(mark=mark, column=column + 1, row=row + 1))
            tiles.append(Tile(column - first_column, row - first_row, width, height))
    columns = max(column for column, _ in cells) - first_column + 1
    rows = max(row for _, row in cells) - first_row + 1
    return SpecialLayout(columns, rows, tuple(tiles))


def _region(cells: dict[tuple[int, int], str], column: int, row: int) -> set[tuple[int, int]]:
    """The cells of the same mark that touch this one side by side, and those that touch them."""
    mark = cells[(column, row)]
    region = {(column, row)}
    todo = [(column, row)]
    while todo:
        c, r = todo.pop()
        for neighbour in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
            if neighbour not in region and cells.get(neighbour) == mark:
                region.add(neighbour)
                todo.append(neighbour)
    return region


def layout_picture(layout: SpecialLayout) -> str:
    """The layout as the picture text that parse_layout reads: # for a small tile, a letter for each larger one."""
    rows = [[EMPTY_CELL] * layout.columns for _ in range(layout.rows)]
    larger = 0
    for tile in layout.tiles:
        if tile.width == 1 and tile.height == 1:
            mark = SMALL_TILE
        else:
            mark = PICTURE_LETTERS[larger % len(PICTURE_LETTERS)]
            larger += 1
        for column in range(tile.column, tile.column + tile.width):
            for row in range(tile.row, tile.row + tile.height):
                rows[row][column] = mark
    return "\n".join("".join(row) for row in rows)


def special_grid(video_width: int, video_height: int, layout: SpecialLayout, sheet: AutoGridRules) -> Grid:
    """The grid of cells of the Special matrix for a video whose upright size is `video_width` x `video_height` (D-023): the largest
    cell at the video's shape whose sheet fits the largest sheet width and height with the margin, header and gaps."""
    if video_width < 1 or video_height < 1:
        raise GridError(_("the size of the video is unknown"))
    if sheet.gap_width < 0 or sheet.gap_height < 0 or sheet.margin < 0 or sheet.header_height < 0:
        raise GridError(_("a gap, the margin or the header is below zero"))
    check_layout(layout)
    space_width = sheet.sheet_max_width - 2 * sheet.margin
    space_height = sheet.sheet_max_height - 2 * sheet.margin - sheet.header_height
    if space_width < 1 or space_height < 1:
        raise GridError(_("the margin and the header leave no room for thumbnails on a sheet of the largest size"))
    aspect = video_width / video_height
    width_by_columns = (space_width - (layout.columns - 1) * sheet.gap_width) / layout.columns
    height_by_rows = (space_height - (layout.rows - 1) * sheet.gap_height) / layout.rows
    width = math.floor(min(width_by_columns, height_by_rows * aspect))
    height = math.floor(width / aspect) if width >= 1 else 0
    if width < 1 or height < 1:
        raise GridError(_('a layout of {columns} x {rows} cells does not fit on a sheet of the largest size').format(columns=layout.columns, rows=layout.rows))
    return Grid(layout.columns, layout.rows, width, height)


def tile_places(grid: Grid, layout: SpecialLayout | None, gap_width: int, gap_height: int) -> list[Place]:
    """The places of the pictures in the order the frames fill them. Without a layout every cell of the grid is a place, row by row,
    as for the Automatic and the Simple matrix; with one, every tile spans its cells and the gaps between them."""
    step_x, step_y = grid.thumbnail_width + gap_width, grid.thumbnail_height + gap_height
    if layout is None:
        return [Place(column * step_x, row * step_y, grid.thumbnail_width, grid.thumbnail_height)
                for row in range(grid.rows) for column in range(grid.columns)]
    return [Place(tile.column * step_x, tile.row * step_y, tile.width * step_x - gap_width, tile.height * step_y - gap_height)
            for tile in sorted(layout.tiles, key=lambda tile: (tile.row, tile.column))]
