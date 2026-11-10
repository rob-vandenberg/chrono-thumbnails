"""The Automatic grid (decision D-003): from the space on the sheet, the video's shape and its length, row by row the grid whose
thumbnails fill the height and whose columns fill the width, the first that holds the frames the length needs; filled so the sheet
has no empty places. The largest sheet width and height are a maximum and a shape: the viewer fits the sheet on screen. Pure: no
process is started here."""
import math
from dataclasses import dataclass

# --- Version ------------------------------------------------------------
__version__ = "autogrid.py 0.0.26"

# --- Version history ----------------------------------------------------
# v0.0.26: The smallest grid comes from the largest tile width instead of the fewest frames, so it suits every shape (D-003)
# v0.0.24: Row by row: the thumbnails fill the height, the columns that fit are rounded up from the profile's share of a tile
#          left over; the first grid that holds the frames wins (D-003)
# v0.0.3: One try per number of rows instead of per number of columns, so even an absurd profile is quick
# v0.0.2: The search stops at the most columns and rows that hold a 1-pixel thumbnail, so no profile value makes it hang
# v0.0.1: Initial


class GridError(Exception):
    """The profile leaves no room for a grid: the reason is in the message, written for the person."""


@dataclass(frozen=True)
class AutoGridRules:
    sheet_max_width: int
    sheet_max_height: int
    margin: int
    header_height: int  # the height the header takes on the sheet, 0 without a header
    gap_width: int
    gap_height: int
    max_seconds_between_frames: float
    largest_thumbnail_width: int  # the shortest video gets rows until its tiles are at most this wide
    smallest_thumbnail_width: int
    smallest_thumbnail_height: int
    extra_column_percent: float = 25.0  # a column more when at least this share of a tile's width is left over


@dataclass(frozen=True)
class Grid:
    columns: int
    rows: int
    thumbnail_width: int
    thumbnail_height: int

    @property
    def frames(self) -> int:
        return self.columns * self.rows


def _space(rules: AutoGridRules) -> tuple[int, int]:
    width = rules.sheet_max_width - 2 * rules.margin
    height = rules.sheet_max_height - 2 * rules.margin - rules.header_height
    if width < 1 or height < 1:
        raise GridError("the margin and the header leave no room for thumbnails on a sheet of this size")
    return width, height


def _thumbnail(columns: int, rows: int, aspect: float, space: tuple[int, int], rules: AutoGridRules) -> tuple[int, int]:
    """The largest thumbnail (width, height) at the video's shape for this grid; (0, 0) when it does not fit."""
    width_by_columns = (space[0] - (columns - 1) * rules.gap_width) / columns
    height_by_rows = (space[1] - (rows - 1) * rules.gap_height) / rows
    width = math.floor(min(width_by_columns, height_by_rows * aspect))
    height = math.floor(width / aspect)
    if width < 1 or height < 1:
        return 0, 0
    return width, height


def _most_places(rules: AutoGridRules) -> tuple[int, int]:
    """The most columns and rows that can hold thumbnails of at least 1 x 1 pixel: beyond them no thumbnail fits."""
    space = _space(rules)
    return (space[0] + rules.gap_width) // (1 + rules.gap_width), (space[1] + rules.gap_height) // (1 + rules.gap_height)


def grid_of_rows(rows: int, aspect: float, rules: AutoGridRules) -> Grid:
    """The grid of this many rows: the thumbnails fill the height, and the columns are as many as fit across, one more when at
    least the profile's share of a tile's width is left over. Then the thumbnail is the largest that fits that grid; 0 x 0 when
    none does."""
    space = _space(rules)
    height = (space[1] - (rows - 1) * rules.gap_height) / rows
    fit = (space[0] + rules.gap_width) / (height * aspect + rules.gap_width) if height > 0 else 0.0
    columns = math.floor(fit)
    if fit - columns >= rules.extra_column_percent / 100:
        columns += 1
    columns = max(1, min(columns, _most_places(rules)[0]))
    width, thumbnail_height = _thumbnail(columns, rows, aspect, space, rules)
    return Grid(columns, rows, width, thumbnail_height)


def row_grid(count: int, aspect: float, rules: AutoGridRules) -> Grid:
    """The grid for at least `count` frames: the fewest rows whose grid holds them. More rows give more places, so the rows are
    found by halving; the grid has 0 x 0 thumbnails when even the most rows do not hold the frames."""
    low, high = 1, max(1, _most_places(rules)[1])
    if grid_of_rows(high, aspect, rules).frames < count:
        return Grid(1, high, 0, 0)
    while low < high:
        middle = (low + high) // 2
        if grid_of_rows(middle, aspect, rules).frames >= count:
            high = middle
        else:
            low = middle + 1
    return grid_of_rows(low, aspect, rules)


def _filled(grid: Grid, rules: AutoGridRules) -> Grid:
    """As many thumbnails of this size as fit in the space: the sheet has no empty places."""
    space = _space(rules)
    columns = max(grid.columns, (space[0] + rules.gap_width) // (grid.thumbnail_width + rules.gap_width))
    rows = max(grid.rows, (space[1] + rules.gap_height) // (grid.thumbnail_height + rules.gap_height))
    return Grid(columns, rows, grid.thumbnail_width, grid.thumbnail_height)


def frames_needed(span_seconds: float, rules: AutoGridRules) -> int:
    """One frame per longest time between frames, and at least one."""
    if rules.max_seconds_between_frames <= 0 or not math.isfinite(rules.max_seconds_between_frames):
        raise GridError("the longest time between frames must be above zero")
    by_length = math.ceil(max(0.0, span_seconds) / rules.max_seconds_between_frames)
    return max(1, by_length)


def fewest_rows(aspect: float, rules: AutoGridRules) -> int:
    """The smallest grid for any video (D-003): the fewest rows whose tiles are at most the profile's largest tile width. Tiles only
    get narrower as rows grow, so the rows are found by halving; the most rows when even they give wider tiles."""
    low, high = 1, max(1, _most_places(rules)[1])
    while low < high:
        middle = (low + high) // 2
        if grid_of_rows(middle, aspect, rules).thumbnail_width <= rules.largest_thumbnail_width:
            high = middle
        else:
            low = middle + 1
    return low


def automatic_grid(span_seconds: float, aspect: float, rules: AutoGridRules) -> Grid:
    """The grid for a video whose frames are taken over `span_seconds` and whose upright shape is `aspect` (width / height): row by
    row, the first grid that holds the frames (D-003). When
    the thumbnails would be smaller than the profile's smallest size, fewer frames are taken, so the time between them grows."""
    if not math.isfinite(aspect) or aspect <= 0:
        raise GridError("the shape of the video is unknown")
    if rules.gap_width < 0 or rules.gap_height < 0 or rules.margin < 0 or rules.header_height < 0:
        raise GridError("a gap, the margin or the header is below zero")
    most_columns, most_rows = _most_places(rules)
    count = min(frames_needed(span_seconds, rules), most_columns * most_rows)  # more frames than 1-pixel places never fit
    count = max(count, grid_of_rows(fewest_rows(aspect, rules), aspect, rules).frames)  # a short video gets the smallest grid
    grid = row_grid(count, aspect, rules)
    if grid.thumbnail_width < rules.smallest_thumbnail_width or grid.thumbnail_height < rules.smallest_thumbnail_height:
        low, high = 1, count  # the most frames whose grid still meets the smallest size; the size only shrinks as frames grow
        while low < high:
            middle = (low + high + 1) // 2
            trial = row_grid(middle, aspect, rules)
            if trial.thumbnail_width >= rules.smallest_thumbnail_width and trial.thumbnail_height >= rules.smallest_thumbnail_height:
                low = middle
            else:
                high = middle - 1
        grid = row_grid(low, aspect, rules)
    if grid.thumbnail_width < 1:
        raise GridError("not even one thumbnail fits on a sheet of this size")
    return _filled(grid, rules)


def sheet_size(grid: Grid, rules: AutoGridRules) -> tuple[int, int]:
    """The sheet as large as its content, never padded (D-006)."""
    width = 2 * rules.margin + grid.columns * grid.thumbnail_width + (grid.columns - 1) * rules.gap_width
    height = 2 * rules.margin + rules.header_height + grid.rows * grid.thumbnail_height + (grid.rows - 1) * rules.gap_height
    return width, height
