"""The Simple matrix (decision D-022): a fixed grid of X by Y tiles of the profile's tile width. The tile height comes from one of four
options, in this order when several are on: As Original, Fit Screen, Force 16:9, Auto Height. Gives the same Grid as the Automatic
grid, so the sheet is drawn and sized the same way (D-006). Pure: no process is started here."""
import math
from dataclasses import dataclass, replace
from enum import Enum

from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, GridError
from chrono_thumbnails.core.language import N_, _

# --- Version ------------------------------------------------------------
__version__ = "simplegrid.py 3.0.131"

# --- Version history ----------------------------------------------------
# v3.0.131: Its messages name Tile width as the screen does (D-034)
# v2.0.123: Its messages name the labels the Settings window shows today
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.68: Tile Height: with no height option on, the tile is the Tile Width by the Tile Height as typed (D-022 item 2.5)
# v0.0.67: Fit Screen with Use Specific timestep fits the width only (D-022)
# v0.0.66: With Use Specific timestep and without Extend Matrix the rows follow the steps (D-024)
# v0.0.58: Extend Matrix: rows are added until every step of the specific timestep has a place (D-024)
# v0.0.56: Initial: the Simple matrix with its height options and the Non-16:9 Adjustments (D-022)

WIDE_SHAPE: float = 16 / 9
WIDE_TOLERANCE: float = 0.01  # a video within 1% of 16:9 counts as 16:9, so 854 x 480 and 1366 x 768 do too


class TileHeight(Enum):
    AS_ORIGINAL = "as_original"  # the tiles at the video's own size; the tile width is not used
    FIT_SCREEN = "fit_screen"  # the largest tiles at the video's shape whose sheet fits the largest sheet width and height
    FORCE_16_9 = "force_16_9"  # the tile height is the tile width x 9 / 16
    AUTO = "auto"  # the tile height from the video's own shape
    TYPED = "typed"  # the tile height as typed in Tile Height; the frame is stretched to it (D-022 item 2.5)


@dataclass(frozen=True)
class SimpleGridRules:
    columns: int  # X Tiles
    rows: int  # Y Tiles
    tile_width: int
    auto_height: bool
    fit_screen: bool
    as_original: bool
    force_16_9: bool
    tile_height: int = 0  # Tile Height: the height when no height option is on; 0 falls back to the video's shape
    fit_screen_shape: bool = False  # Non-16:9 Adjustments: the matrix is adjusted to the screen's shape
    swap_for_vertical: bool = False  # Non-16:9 Adjustments: for a vertical video the tile width is used as the tile height
    stepped: bool = False  # Use Specific timestep: Fit Screen then fits the width only, the height of the sheet being free


def tile_height_option(rules: SimpleGridRules) -> TileHeight:
    """The height option that counts when several are on: As Original, then Fit Screen, then Force 16:9, then Auto Height. With
    none on, the tile is the Tile Width by the Tile Height, both as typed (0.0.68)."""
    if rules.as_original:
        return TileHeight.AS_ORIGINAL
    if rules.fit_screen:
        return TileHeight.FIT_SCREEN
    if rules.force_16_9:
        return TileHeight.FORCE_16_9
    if rules.auto_height:
        return TileHeight.AUTO
    return TileHeight.TYPED  # none of them on: the Tile Height as typed, as the reference program does (0.0.68)


def is_wide(width: int, height: int) -> bool:
    """True for a video of 16:9, within 1%."""
    return abs(width / height / WIDE_SHAPE - 1) <= WIDE_TOLERANCE


def _space(sheet: AutoGridRules) -> tuple[int, int]:
    width = sheet.sheet_max_width - 2 * sheet.margin
    height = sheet.sheet_max_height - 2 * sheet.margin - sheet.header_height
    if width < 1 or height < 1:
        raise GridError(_("the margin and the header leave no room for thumbnails on a sheet of the largest size"))
    return width, height


def _fit_screen_tile(columns: int, rows: int, aspect: float, sheet: AutoGridRules, stepped: bool = False) -> tuple[int, int]:
    """The largest tile at the video's shape whose sheet fits the largest sheet width and height. With Use Specific timestep only
    the width is fitted and the height of the sheet is free, as in the reference program (D-022)."""
    space_width, space_height = _space(sheet)
    width_by_columns = (space_width - (columns - 1) * sheet.gap_width) / columns
    height_by_rows = (space_height - (rows - 1) * sheet.gap_height) / rows
    width = math.floor(width_by_columns if stepped else min(width_by_columns, height_by_rows * aspect))
    height = math.floor(width / aspect) if width >= 1 else 0
    if width < 1 or height < 1:
        raise GridError(_('{columns} x {rows} tiles do not fit on a sheet of the largest size').format(columns=columns, rows=rows))
    return width, height


def _set_tile(tile_width: int, shape: float, swapped: bool) -> tuple[int, int]:
    """The tile of the profile's tile width at this shape (width / height); swapped, the tile width is the tile's height."""
    if swapped:
        return math.floor(tile_width * shape), tile_width
    return tile_width, math.floor(tile_width / shape)


def _sheet_shape(columns: int, rows: int, tile: tuple[int, int], sheet: AutoGridRules) -> float:
    width = 2 * sheet.margin + columns * tile[0] + (columns - 1) * sheet.gap_width
    height = 2 * sheet.margin + sheet.header_height + rows * tile[1] + (rows - 1) * sheet.gap_height
    return width / height


def _screen_shaped(columns: int, rows: int, tile: tuple[int, int], sheet: AutoGridRules) -> tuple[int, int]:
    """Non-16:9 Adjustments, "fit your Screen's Aspect Ratio": the X x Y tiles are laid out again in the columns and rows whose sheet
    comes closest to the shape of the largest sheet width and height. The rows are as many as the tiles need, so no tile is lost.
    The sheet grows wider with every column, so the columns are found by halving."""
    if sheet.sheet_max_width < 1 or sheet.sheet_max_height < 1:
        raise GridError(_("the largest sheet width and height must be above zero to fit the screen's shape"))
    screen = sheet.sheet_max_width / sheet.sheet_max_height
    tiles = columns * rows

    def layout(count: int) -> tuple[int, int]:
        return count, -(-tiles // count)

    low, high = 1, tiles
    while low < high:  # the fewest columns whose sheet is at least as wide as the screen's shape
        middle = (low + high) // 2
        if _sheet_shape(*layout(middle), tile, sheet) >= screen:
            high = middle
        else:
            low = middle + 1
    candidates = [layout(count) for count in (low - 1, low) if count >= 1]
    return min(candidates, key=lambda grid: abs(math.log(_sheet_shape(grid[0], grid[1], tile, sheet) / screen)))


def simple_grid(video_width: int, video_height: int, simple: SimpleGridRules, sheet: AutoGridRules) -> Grid:
    """The Simple matrix for a video whose upright size is `video_width` x `video_height` (D-022). The margin, header and gaps come
    from `sheet`, as for the Automatic grid; its largest sheet width and height count only for Fit Screen and the screen's shape."""
    if video_width < 1 or video_height < 1:
        raise GridError(_("the size of the video is unknown"))
    if sheet.gap_width < 0 or sheet.gap_height < 0 or sheet.margin < 0 or sheet.header_height < 0:
        raise GridError(_("a gap, the margin or the header is below zero"))
    if simple.columns < 1 or simple.rows < 1:
        raise GridError(_("Columns and Rows must be at least 1"))
    aspect = video_width / video_height
    option = tile_height_option(simple)
    if option is TileHeight.AS_ORIGINAL:
        return Grid(simple.columns, simple.rows, video_width, video_height)
    if option is TileHeight.FIT_SCREEN:
        return Grid(simple.columns, simple.rows, *_fit_screen_tile(simple.columns, simple.rows, aspect, sheet, simple.stepped))
    if simple.tile_width < 1:
        raise GridError(_('{name} must be at least 1').format(name=_(N_("Tile width"))))
    swapped = simple.swap_for_vertical and video_height > video_width
    if option is TileHeight.FORCE_16_9:
        tile = _set_tile(simple.tile_width, 1 / WIDE_SHAPE if swapped else WIDE_SHAPE, swapped)
    elif option is TileHeight.TYPED and simple.tile_height >= 1:
        tile = (simple.tile_height, simple.tile_width) if swapped else (simple.tile_width, simple.tile_height)
    else:
        tile = _set_tile(simple.tile_width, aspect, swapped)
    if tile[0] < 1 or tile[1] < 1:
        raise GridError(_('{name} {value} leaves a tile of less than 1 pixel for this video').format(name=_(N_("Tile width")), value=simple.tile_width))
    columns, rows = simple.columns, simple.rows
    if option is TileHeight.AUTO and simple.fit_screen_shape and not is_wide(video_width, video_height):
        columns, rows = _screen_shaped(columns, rows, tile, sheet)
    return Grid(columns, rows, tile[0], tile[1])


def fewer_rows(simple: SimpleGridRules, places: int) -> SimpleGridRules:
    """Use Specific timestep without Extend Matrix (D-024): the rows follow the steps, never more than the Y Tiles and never
    fewer than one, as the reference program does. A short video so gets fewer rows than the Y Tiles."""
    if simple.columns < 1:
        return simple
    return replace(simple, rows=max(1, min(simple.rows, -(-places // simple.columns))))


def extended(simple: SimpleGridRules, places: int) -> SimpleGridRules:
    """Extend Matrix of the specific timestep (D-024): the X Tiles stay, rows are added until the grid holds `places`; never fewer
    rows than the Y Tiles. X Tiles below 1 are left for simple_grid to refuse."""
    if simple.columns < 1:
        return simple
    return replace(simple, rows=max(simple.rows, -(-places // simple.columns)))
