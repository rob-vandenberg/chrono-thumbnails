"""Draws a thumbnail sheet: the background, the header with the video's details, the thumbnails in their grid and the time text in
each thumbnail (decisions D-003, D-004, D-006). Draws on a QImage only, so it works in a job's thread and without a screen."""
import math
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QPen

from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, GridError, sheet_size
from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.engine.grab import Frame

# --- Version ------------------------------------------------------------
__version__ = "sheet.py 0.0.4"

# --- Version history ----------------------------------------------------
# v0.0.4: The project is called Chrono Thumbnails
# v0.0.3: The contour has its own on and off, and Contour 1, 2 or 3
# v0.0.2: A sheet too large to make gives an error, never an empty picture
# v0.0.1: Initial

CONTOUR_WIDTH: dict[str, float] = {"contour_1": 2.0, "contour_2": 3.5, "contour_3": 5.0}  # pen width; half of it shows outside the letters
TIME_TEXT_INSET: int = 3  # pixels between the time text and the thumbnail's edges


def clock(seconds: float) -> str:
    whole = max(0, int(seconds))
    return f"{whole // 3600:02d}:{whole % 3600 // 60:02d}:{whole % 60:02d}"


def _size_text(size: int, unit: str) -> str:
    match unit:
        case "gb":
            return f"{size / 1024 ** 3:.2f} GB"
        case "mb":
            return f"{round(size / 1024 ** 2)} MB"
        case _:
            return f"{size} bytes"


def header_lines(path: Path, info: VideoInfo, profile: Profile) -> list[str]:
    """The header's lines of text, each detail only when the profile shows it."""
    if not profile.flag("header_on"):
        return []
    lines: list[str] = []
    name = str(path) if profile.flag("show_folder") else path.name
    if profile.flag("show_file_name") or profile.flag("show_folder"):
        lines.append(name if profile.flag("show_file_name") else str(path.parent))
    details: list[str] = []
    unit = profile.text("size_unit")
    if unit != "none" and info.file_size_bytes is not None:
        details.append(f"Size: {_size_text(info.file_size_bytes, unit)}")
    if profile.flag("show_resolution"):
        details.append(f"Resolution: {info.display_width}x{info.display_height}")
    if profile.flag("show_fps") and info.frames_per_second:
        details.append(f"{info.frames_per_second:.3g} fps")
    if profile.flag("show_duration"):
        details.append(f"Length: {clock(info.duration_seconds)}")
    if profile.flag("show_bitrate") and info.bitrate_bits_per_second is not None:
        details.append(f"Bitrate: {info.bitrate_bits_per_second / 1_000_000:.2f} Mb/s")
    if details:
        lines.append("   ".join(details))
    technical: list[str] = []
    if profile.flag("show_video_details") and info.video_codec:
        technical.append(f"Video: {info.video_codec}")
    if profile.flag("show_audio_details"):
        technical.append(f"Audio: {info.audio_codec or 'none'}")
    if profile.flag("show_subtitles"):
        technical.append(f"Subtitles: {'yes' if info.has_subtitles else 'no'}")
    if technical:
        lines.append("   ".join(technical))
    return lines


def header_font(profile: Profile) -> QFont:
    font = QFont(profile.text("header_font"))
    font.setPixelSize(max(1, profile.whole("header_font_size")))
    font.setBold(profile.flag("header_bold"))
    return font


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
    x = left + width - TIME_TEXT_INSET - metrics.horizontalAdvance(text) if corner.endswith("right") else left + TIME_TEXT_INSET
    y = top + TIME_TEXT_INSET + metrics.ascent() if corner.startswith("top") else top + height - TIME_TEXT_INSET - metrics.descent()
    path = QPainterPath()
    path.addText(QPointF(x, y), font, text)
    painter.save()
    painter.setClipRect(left, top, width, height)
    painter.setOpacity(max(0, min(100, profile.whole("time_opacity"))) / 100)
    contour = CONTOUR_WIDTH.get(profile.text("time_contour"), 0.0) if profile.flag("time_contour_on") else 0.0
    if contour > 0:
        painter.strokePath(path, QPen(QColor(profile.text("time_contour_colour")), contour, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.fillPath(path, QColor(profile.text("time_colour")))
    painter.restore()


@dataclass(frozen=True)
class SheetLayout:
    grid: Grid
    rules: AutoGridRules
    lines: list[str]


def draw_sheet(layout: SheetLayout, frames: list[Frame], profile: Profile) -> QImage:
    """The sheet as large as its content. Frames fill the places row by row; a place without a frame stays background."""
    width, height = sheet_size(layout.grid, layout.rules)
    image = QImage(width, height, QImage.Format.Format_RGB32)
    if image.isNull():
        raise GridError(f"a sheet of {width} x {height} pixels is too large to make on this computer")
    image.fill(QColor(profile.text("background_colour")))
    painter = QPainter(image)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        margin = layout.rules.margin
        position = profile.text("header_position")
        header_at_top = position.startswith("top")
        grid_top = margin + (layout.rules.header_height if header_at_top else 0)
        if layout.lines:
            font = header_font(profile)
            painter.setFont(font)
            painter.setPen(QColor(profile.text("header_colour")))
            spacing = QFontMetrics(font).lineSpacing()
            header_top = margin if header_at_top else grid_top + layout.grid.rows * layout.grid.thumbnail_height + (layout.grid.rows - 1) * layout.rules.gap_height + margin
            alignment = Qt.AlignmentFlag.AlignRight if position.endswith("right") else Qt.AlignmentFlag.AlignLeft
            for number, line in enumerate(layout.lines):
                painter.drawText(margin, header_top + number * spacing, width - 2 * margin, spacing, int(alignment | Qt.AlignmentFlag.AlignVCenter), line)
        for index, frame in enumerate(frames[: layout.grid.frames]):
            row, column = divmod(index, layout.grid.columns)
            left = margin + column * (layout.grid.thumbnail_width + layout.rules.gap_width)
            top = grid_top + row * (layout.grid.thumbnail_height + layout.rules.gap_height)
            painter.drawImage(left, top, _image_of(frame))
            if profile.flag("time_on"):
                _draw_time(painter, profile, left, top, layout.grid.thumbnail_width, layout.grid.thumbnail_height, frame.position_seconds)
    finally:
        painter.end()
    return image
