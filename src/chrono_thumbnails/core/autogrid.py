"""The Automatic grid (decision D-003): from the space on the sheet, the video's shape and its length, row by row the grid whose
thumbnails fill the height and whose columns fill the width, the first that holds the frames the length needs; filled so the sheet
has no empty places. The fewest and most rows come from the profile's rows for a square video and the video's shape. The largest
sheet width and height are a maximum and a shape: the viewer fits the sheet on screen. Pure: no process is started here."""
import math
from dataclasses import dataclass
from chrono_thumbnails.core.language import N_, _

# --- Version ------------------------------------------------------------
__version__ = "autogrid.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: check_sheet_rules and largest_space, shared by the Simple and Special matrix (D-034)
# v3.0.131: Its messages name the rows for a square video as the screen does (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.58: Extend Matrix: a grid for a given number of frames, the most rows not counting (D-024)
# v0.0.41: The rows for a shape are rounded down instead of to the nearest: a 3:4 video starts at 2 rows (D-003)
# v0.0.38: The smallest and largest grid come from the fewest and most rows of a square video, times the square root of the
#          video's shape, instead of tile sizes in pixels, so the limits suit every shape (D-003)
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
    fewest_rows_square: int  # the rows of the smallest grid for a square video; a video of another shape gets this times √shape
    most_rows_square: int  # the rows of the largest grid for a square video; a longer video gets frames further apart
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


def check_sheet_rules(rules: AutoGridRules) -> None:
    """No gap, margin or header below zero, for every kind of grid."""
    if rules.gap_width < 0 or rules.gap_height < 0 or rules.margin < 0 or rules.header_height < 0:
        raise GridError(_("a gap, the margin or the header is below zero"))


def largest_space(rules: AutoGridRules) -> tuple[int, int]:
    """The room for thumbnails on a sheet of the largest width and height, inside the margin and under the header."""
    width = rules.sheet_max_width - 2 * rules.margin
    height = rules.sheet_max_height - 2 * rules.margin - rules.header_height
    if width < 1 or height < 1:
        raise GridError(_("the margin and the header leave no room for thumbnails on a sheet of the largest size"))
    return width, height


def _space(rules: AutoGridRules) -> tuple[int, int]:
    width = rules.sheet_max_width - 2 * rules.margin
    height = rules.sheet_max_height - 2 * rules.margin - rules.header_height
    if width < 1 or height < 1:
        raise GridError(_("the margin and the header leave no room for thumbnails on a sheet of this size"))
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


def _filled(grid: Grid, rules: AutoGridRules) -> Grid:
    """As many thumbnails of this size as fit in the space: the sheet has no empty places."""
    space = _space(rules)
    columns = max(grid.columns, (space[0] + rules.gap_width) // (grid.thumbnail_width + rules.gap_width))
    rows = max(grid.rows, (space[1] + rules.gap_height) // (grid.thumbnail_height + rules.gap_height))
    return Grid(columns, rows, grid.thumbnail_width, grid.thumbnail_height)


def frames_needed(span_seconds: float, rules: AutoGridRules) -> int:
    """One frame per longest time between frames, and at least one."""
    if rules.max_seconds_between_frames <= 0 or not math.isfinite(rules.max_seconds_between_frames):
        raise GridError(_("the longest time between frames must be above zero"))
    by_length = math.ceil(max(0.0, span_seconds) / rules.max_seconds_between_frames)
    return max(1, by_length)


ROUNDING_ALLOWANCE: float = 1e-9  # 9 x √(16/9) is exactly 12, but a computer may get 11.999999999: rounded down that would be 11


def rows_for_shape(square_rows: int, aspect: float) -> int:
    """The rows for a video of this shape (D-003): the rows of a square video times the square root of the shape (width / height),
    rounded down; so the tiles of every shape have about the same area. A grid has at least one row."""
    return max(1, math.floor(square_rows * math.sqrt(aspect) + ROUNDING_ALLOWANCE))


def _most_fitting_rows(aspect: float, rules: AutoGridRules) -> int:
    """The most rows whose grid still holds a thumbnail of at least 1 x 1 pixel; 1 when not even one row does. Tiles only shrink as
    rows grow, so the rows are found by halving."""
    low, high = 1, max(1, _most_places(rules)[1])
    while low < high:
        middle = (low + high + 1) // 2
        if grid_of_rows(middle, aspect, rules).thumbnail_width >= 1:
            low = middle
        else:
            high = middle - 1
    return low


def automatic_grid(span_seconds: float, aspect: float, rules: AutoGridRules, at_least: int | None = None) -> Grid:
    """The grid for a video whose frames are taken over `span_seconds` and whose upright shape is `aspect` (width / height): row by
    row from the fewest rows to the most rows for its shape, the first grid that holds the frames (D-003). A longer video gets the
    grid of the most rows, so the time between its frames grows. With `at_least` (Extend Matrix of the specific timestep, D-024)
    the grid holds that many frames instead, the most rows not counting, as far as a tile of 1 pixel goes."""
    if not math.isfinite(aspect) or aspect <= 0:
        raise GridError(_("the shape of the video is unknown"))
    check_sheet_rules(rules)
    if rules.fewest_rows_square < 1:
        raise GridError(_('{name} must be at least 1').format(name=_(N_("Fewest rows for a square video"))))
    if rules.most_rows_square < rules.fewest_rows_square:
        raise GridError(_('{name} must be at least {other}').format(name=_(N_("Most rows for a square video")),
                                                                  other=_(N_("Fewest rows for a square video"))))
    count = frames_needed(span_seconds, rules) if at_least is None else at_least
    fitting = _most_fitting_rows(aspect, rules)
    low = min(rows_for_shape(rules.fewest_rows_square, aspect), fitting)
    high = min(max(low, rows_for_shape(rules.most_rows_square, aspect)), fitting) if at_least is None else fitting
    while low < high:  # more rows give more places, so the rows are found by halving
        middle = (low + high) // 2
        if grid_of_rows(middle, aspect, rules).frames >= count:
            high = middle
        else:
            low = middle + 1
    grid = grid_of_rows(low, aspect, rules)
    if grid.thumbnail_width < 1:
        raise GridError(_("not even one thumbnail fits on a sheet of this size"))
    return _filled(grid, rules)


def sheet_size(grid: Grid, rules: AutoGridRules) -> tuple[int, int]:
    """The sheet as large as its content, never padded (D-006)."""
    width = 2 * rules.margin + grid.columns * grid.thumbnail_width + (grid.columns - 1) * rules.gap_width
    height = 2 * rules.margin + rules.header_height + grid.rows * grid.thumbnail_height + (grid.rows - 1) * rules.gap_height
    return width, height
