"""Draws a thumbnail sheet: the background, the header with the video's details, the thumbnails in their grid, the time text in
each thumbnail and the tile effects (decisions D-003, D-004, D-006, D-025). Draws on a QImage only, so it works in a job's thread and without a screen."""
import math
from collections.abc import Sequence
from dataclasses import dataclass

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QPen, QTransform

from chrono_thumbnails.config.fields import at_right, at_top
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, GridError, sheet_size
from chrono_thumbnails.core.headertext import clock, filled_lines, variable_values
from chrono_thumbnails.core.sheetblock import FrameMark
from chrono_thumbnails.core.specialgrid import Place, SpecialLayout, tile_places
from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.engine.grab import Frame
from chrono_thumbnails.ui.sheeteffects import (Effects, draw_background, draw_outside_border, draw_shadow, draw_tile_edges,
                                                draw_watermark, effects_of, tile_path)
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "sheet.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: One _draw_tile; sheet_picture holds the size check, with QT_LARGEST_SIZE (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v1.1.78: The sheet carries the video, the moments and the places of its frames behind its picture (D-028)
# v0.0.70: The tile's shape follows the Cut Corners template (D-025)
# v0.0.67: Force 16:9 draws bars around the frame instead of stretching it (D-022, D-025)
# v0.0.65: A part of Multi-Files carries its stamp "[001 / 003]" in the top corner away from the header (D-026 item 6)
# v0.0.61: One frame as a picture of its own, with or without the tile effects and the watermark; a video by web address (D-027)
# v0.0.59: The tile effects, the outside border, the own background and the watermark; a frame smaller than its tile is centred in
#          it; the file size in the header with thousands separated by spaces (D-025)
# v0.0.58: A place may have no frame: the Timeline Flow fills the places in its own order, a specific timestep may fill fewer (D-024)
# v0.0.57: A layout of the Special matrix: tiles of different sizes, each frame in its own tile (D-023)
# v0.0.20: The header is the profile's header text with its variables filled in (D-020)
# v0.0.4: The project is called Chrono Thumbnails
# v0.0.3: The contour has its own on and off, and Contour 1, 2 or 3
# v0.0.2: A sheet too large to make gives an error, never an empty picture
# v0.0.1: Initial

__all__ = ["SheetLayout", "clock", "draw_sheet", "draw_shot", "header_font", "header_height", "header_lines", "time_font"]

CONTOUR_WIDTH: dict[str, float] = {"contour_1": 2.0, "contour_2": 3.5, "contour_3": 5.0}  # pen width; half of it shows outside the letters
TIME_TEXT_INSET: int = 3  # pixels between the time text and the thumbnail's edges


def header_lines(path: Video, info: VideoInfo, profile: Profile) -> list[str]:
    """The header's lines: the profile's header text with each variable replaced by the video's detail (D-020)."""
    return filled_lines(profile.text("header_template"), variable_values(path, info, profile.flag("thousands_with_spaces")))


def header_font(profile: Profile) -> QFont:
    font = QFont(profile.text("header_font"))
    font.setPixelSize(max(1, profile.whole("header_font_size")))
    font.setBold(profile.flag("header_bold"))
    return font


def stamp_band(profile: Profile) -> int:
    """The line a part of Multi-Files keeps free at the top of the sheet for its stamp "[001 / 003]" (D-026 item 6)."""
    return QFontMetrics(header_font(profile)).lineSpacing()


def header_height(lines: list[str], profile: Profile) -> int:
    """The lines plus the margin between the header and the thumbnails; 0 without lines."""
    if not lines:
        return 0
    return len(lines) * QFontMetrics(header_font(profile)).lineSpacing() + max(0, profile.whole("margin"))


def time_font(profile: Profile, thumbnail_width: int, text: str) -> QFont | None:
    """The time text's font (D-004): the profile's size, smaller when the text would take more than the profile's share of the width.
    None when not even a 1-pixel font fits."""
    font = QFont(profile.text("time_font"))
    font.setBold(profile.flag("time_bold"))
    limit = thumbnail_width * profile.whole("time_max_width_percent") / 100
    size = profile.whole("time_font_size")
    while size >= 1:
        font.setPixelSize(size)
        width = QFontMetrics(font).horizontalAdvance(text)
        if width <= limit:
            return font
        size = min(size - 1, math.floor(size * limit / width)) if width > 0 else size - 1
    return None


def _image_of(frame: Frame) -> QImage:
    return QImage(frame.rgb, frame.width, frame.height, frame.width * 3, QImage.Format.Format_RGB888).copy()


def _draw_time(painter: QPainter, profile: Profile, left: int, top: int, width: int, height: int, seconds: float) -> None:
    text = clock(seconds)
    font = time_font(profile, width, text)
    if font is None:
        return
    metrics = QFontMetrics(font)
    corner = profile.text("time_corner")
    x = left + width - TIME_TEXT_INSET - metrics.horizontalAdvance(text) if at_right(corner) else left + TIME_TEXT_INSET
    y = top + TIME_TEXT_INSET + metrics.ascent() if at_top(corner) else top + height - TIME_TEXT_INSET - metrics.descent()
    path = QPainterPath()
    path.addText(QPointF(x, y), font, text)
    painter.save()
    painter.setClipRect(left, top, width, height)
    painter.setOpacity(max(0, min(100, profile.whole("time_opacity"))) / 100)
    contour = CONTOUR_WIDTH[profile.text("time_contour")] if profile.flag("time_contour_on") else 0.0
    if contour > 0:
        painter.strokePath(path, QPen(QColor(profile.text("time_contour_colour")), contour, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.fillPath(path, QColor(profile.text("time_colour")))
    painter.restore()


@dataclass(frozen=True)
class SheetLayout:
    grid: Grid
    rules: AutoGridRules
    lines: list[str]
    special: SpecialLayout | None = None  # the Special matrix's tiles on the grid's cells; None: every cell is a tile (D-023)

    def places(self) -> list[Place]:
        """Where the frames go, in their order, from the top left corner of the thumbnails."""
        return tile_places(self.grid, self.special, self.rules.gap_width, self.rules.gap_height)


def _draw_frame(painter: QPainter, effects: Effects, frame: Frame, place_left: int, place_top: int, width: int, height: int) -> None:
    """The frame in its tile, centred when it is smaller than the tile (D-025), grey with Gray Scale Tiles, inside the tile's
    rounded corners with Cut Corners."""
    image = _image_of(frame)
    if effects.greyscale:
        image = image.convertToFormat(QImage.Format.Format_Grayscale8)
    left, top = place_left + (width - frame.width) // 2, place_top + (height - frame.height) // 2
    if effects.corners is None:
        painter.drawImage(left, top, image)
        return
    brush = QBrush(image)
    brush.setTransform(QTransform.fromTranslate(left, top))
    shape = tile_path(place_left, place_top, width, height, effects.corners).intersected(tile_path(left, top, frame.width, frame.height, None))
    painter.fillPath(shape, brush)


def grid_top_of(layout: SheetLayout, profile: Profile, stamp: str = "") -> int:
    """The first line of the thumbnails, under the margin, the stamp's line and the header when the header stands on top."""
    band = stamp_band(profile) if stamp else 0
    header_on_top = at_top(profile.text("header_position"))
    return layout.rules.margin + band + (layout.rules.header_height - band if header_on_top else 0)


def frame_marks(layout: SheetLayout, frames: Sequence[Frame | None], profile: Profile, stamp: str = "") -> list[FrameMark]:
    """Where every frame stands in the finished sheet and what moment of the video it shows, for the block the sheet carries
    behind its picture (D-028). A place without a frame has nothing to say and is left out."""
    margin, grid_top = layout.rules.margin, grid_top_of(layout, profile, stamp)
    return [FrameMark(margin + place.left, grid_top + place.top, place.width, place.height, frame.position_seconds)
            for place, frame in zip(layout.places(), frames, strict=False) if frame is not None]


def _draw_tile(painter: QPainter, profile: Profile, effects: Effects, frame: Frame, left: int, top: int, width: int, height: int,
               bars: QColor | None) -> None:
    """One tile: the bars, the frame, the tile's edges and the time text, on the sheet or on a shot of its own."""
    if bars is not None:  # Force 16:9: the frame keeps its shape and the bars fill the rest of the tile
        painter.fillPath(tile_path(left, top, width, height, effects.corners), bars)
    _draw_frame(painter, effects, frame, left, top, width, height)
    draw_tile_edges(painter, effects, left, top, width, height)
    if profile.flag("time_on"):
        _draw_time(painter, profile, left, top, width, height, frame.position_seconds)


QT_LARGEST_SIZE: int = 2**31 - 1  # Qt holds a picture's width and height in a 32-bit number


def sheet_picture(width: int, height: int) -> QImage:
    """An empty sheet of this size; GridError when this computer cannot hold it."""
    image = QImage(width, height, QImage.Format.Format_RGB32) if width <= QT_LARGEST_SIZE and height <= QT_LARGEST_SIZE else QImage()
    if image.isNull():
        raise GridError(_('a sheet of {width} x {height} pixels is too large to make on this computer').format(width=width, height=height))
    return image


def draw_sheet(layout: SheetLayout, frames: Sequence[Frame | None], profile: Profile, effects: Effects | None = None,
               stamp: str = "", bars: QColor | None = None) -> QImage:
    """The sheet as large as its content. The frames go to the places in the places' order; a place without a frame (None, or past
    the last frame) stays background. `stamp` is the mark of a part of Multi-Files ("[001 / 003]"), drawn in the header's font and
    colour in the top right corner, on a line of its own that the layout keeps free for it (stamp_band, D-026 item 6). The effects are those of the profile unless given; reading them
    raises ValueError for a bad value or picture (D-025). `bars` fills the room a frame leaves in its tile, for Force 16:9
    without Use it for 16:9: the reference program's black bars (D-022)."""
    effects = effects_of(profile) if effects is None else effects
    width, height = sheet_size(layout.grid, layout.rules)
    image = sheet_picture(width, height)
    image.fill(QColor(profile.text("background_colour")))
    painter = QPainter(image)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        margin = layout.rules.margin
        draw_background(painter, effects, width, height)
        draw_outside_border(painter, effects, width, height)
        position = profile.text("header_position")
        header_at_top = at_top(position)
        band = stamp_band(profile) if stamp else 0  # the stamp has a line of its own at the top, so it covers nothing (D-026 item 6)
        grid_top = grid_top_of(layout, profile, stamp)
        if layout.lines:
            font = header_font(profile)
            painter.setFont(font)
            painter.setPen(QColor(profile.text("header_colour")))
            spacing = QFontMetrics(font).lineSpacing()
            header_top = margin + band if header_at_top else grid_top + layout.grid.rows * layout.grid.thumbnail_height + (layout.grid.rows - 1) * layout.rules.gap_height + margin
            alignment = Qt.AlignmentFlag.AlignRight if at_right(position) else Qt.AlignmentFlag.AlignLeft
            for number, line in enumerate(layout.lines):
                painter.drawText(margin, header_top + number * spacing, width - 2 * margin, spacing, int(alignment | Qt.AlignmentFlag.AlignVCenter), line)
        if stamp:  # the part of Multi-Files, in the top right corner of its own line (D-026 item 6)
            painter.setFont(header_font(profile))
            painter.setPen(QColor(profile.text("header_colour")))
            painter.drawText(margin, margin, width - 2 * margin, band,
                             int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter), stamp)
        filled = [(place, frame) for place, frame in zip(layout.places(), frames) if frame is not None]
        for place, _frame in filled:  # every shadow before every tile, so a shadow never covers a neighbouring tile
            draw_shadow(painter, effects, margin + place.left, grid_top + place.top, place.width, place.height)
        for place, frame in filled:
            _draw_tile(painter, profile, effects, frame, margin + place.left, grid_top + place.top, place.width, place.height, bars)
        draw_watermark(painter, effects, width, height, margin)
    finally:
        painter.end()
    return image


def draw_shot(frame: Frame, profile: Profile, effects: Effects, with_effects: bool, with_watermark: bool,
              tile: tuple[int, int] | None = None, bars: QColor | None = None) -> QImage:
    """One frame as a picture of its own, for Save each frame capture as a separate output file (D-027): the frame as it is; with
    Apply effects on shot the whole tile of the sheet, so it looks the same as there: `tile` is the tile's size (the frame plus
    the white border around it, and the 16:9 tile with Force 16:9), `bars` fills the room the frame leaves in it, and the tile
    effects and the time text follow the tile, without the shadow, which lies outside it; with Apply watermark on shot the
    profile's watermark over it, without a margin."""
    image = _image_of(frame)
    if not with_effects and (not with_watermark or effects.watermark is None):
        return image
    width, height = tile if tile is not None and with_effects else (frame.width, frame.height)
    width, height = max(width, frame.width), max(height, frame.height)
    shot = QImage(width, height, QImage.Format.Format_RGB32)
    shot.fill(QColor(profile.text("background_colour")))
    painter = QPainter(shot)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        if with_effects:
            _draw_tile(painter, profile, effects, frame, 0, 0, width, height, bars)
        else:
            painter.drawImage(0, 0, image)
        if with_watermark:
            draw_watermark(painter, effects, width, height, 0)
    finally:
        painter.end()
    return shot
