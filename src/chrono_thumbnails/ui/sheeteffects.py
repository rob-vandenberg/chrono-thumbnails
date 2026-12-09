"""The tile effects and the background of a sheet (decision D-025): the outline, the white border, the drop shadow, grey frames and
cut corners of each tile; the outside border, the own background picture and the watermark of the whole sheet. The values are read
and checked once per video, before any frame is taken, so a bad value or an unreadable picture fails only that video (OR-4)."""
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter, QPainterPath, QPolygonF

from chrono_thumbnails.config.fields import BY_KEY, at_right, at_top
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.core.sheetshape import Corners, tile_corners
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "sheeteffects.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: unlimited_reader: Qt's allocation limit off before every read (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.100: A message names the field by its full name, as the labels of the Settings window are shorter (D-029)
# v0.0.70: Cut Corners cuts a corner off straight, by the template chosen, instead of rounding every corner (D-025)
# v0.0.67: The Outside border is a line of one pixel at the very edge of the sheet, as in the reference program (D-025)
# v0.0.60: A background or watermark over 256 MB decoded is read too
# v0.0.59: Initial: the tile effects, the outside border, the own background and the watermark (D-025)

__all__ = ["Effects", "Shadow", "Watermark", "draw_background", "draw_outside_border", "draw_shadow", "draw_tile_edges",
           "draw_watermark", "effects_of", "tile_path"]


@dataclass(frozen=True)
class Shadow:
    colour: QColor
    opacity: float  # 0 to 1
    offset: int  # pixels to the right and down; with contour: on every side
    contour: bool  # True: the shadow lies around the whole tile instead of behind it to the bottom right


@dataclass(frozen=True)
class Watermark:
    image: QImage  # with its transparency colour already made transparent
    opacity: float  # 0 to 1
    corner: str  # one of the CORNERS of fields.py


@dataclass(frozen=True)
class Effects:
    outline: QColor | None  # Tile outlines; None when off
    outline_px: int
    white_border_px: int  # 0 when off
    shadow: Shadow | None
    greyscale: bool
    outside_border: QColor | None  # a line of one pixel around the whole sheet in this colour; None when off
    corners: Corners | None  # Cut Corners: which corners are cut off straight; None when off (D-025)
    background: QImage | None  # Your background
    watermark: Watermark | None
    zoom_small: bool  # Zoom-in small imported pictures: a picture smaller than its room is scaled up

    @property
    def plain_tiles(self) -> bool:
        """True when a frame is drawn as it is, without rounded corners or grey."""
        return self.corners is None and not self.greyscale


WHITE_BORDER_COLOUR = "#ffffff"  # the colour of White border around each frame

def _label(key: str) -> str:
    return _(BY_KEY[key].name)


def _not_below_zero(profile: Profile, key: str) -> int:
    value = profile.whole(key)
    if value < 0:
        raise ValueError(_('{label} must be 0 or more, not {value}').format(label=_label(key), value=value))
    return value


def _share(profile: Profile, key: str) -> float:
    value = profile.whole(key)
    if not 0 <= value <= 100:
        raise ValueError(_('{label} must be from 0 to 100, not {value}').format(label=_label(key), value=value))
    return value / 100


def unlimited_reader(path: Path) -> QImageReader:
    """A reader of the picture at path without Qt's limit: Qt refuses pictures over 256 MB decoded (a large panorama); the program
    sets no limit (OR-2)."""
    reader = QImageReader(str(path))
    # process-wide Qt limit, set before every read so no other setting leaves a large picture unread (OR-2)
    QImageReader.setAllocationLimit(0)
    return reader


def _picture(profile: Profile, on_key: str, path_key: str) -> QImage:
    """The picture of a path field; raises ValueError naming the option when none is chosen or it cannot be read."""
    text = profile.text(path_key).strip()
    if not text:
        raise ValueError(_('{label}: no picture is chosen').format(label=_label(on_key)))
    reader = unlimited_reader(Path(text))
    reader.setAutoTransform(True)
    image = reader.read()
    if image.isNull():
        raise ValueError(_('{label}: the picture {text} cannot be read ({errorString})').format(label=_label(on_key), text=text, errorString=reader.errorString()))
    return image


def _without_colour(image: QImage, colour: QColor) -> QImage:
    """The picture with every pixel of exactly this colour transparent; its own transparency stays."""
    result = image.convertToFormat(QImage.Format.Format_ARGB32)
    mask = result.createMaskFromColor(QColor(colour.red(), colour.green(), colour.blue()).rgb(), Qt.MaskMode.MaskOutColor)
    mask.setColorTable([0x00000000, 0xFF000000])  # the colour's pixels are 0 in the mask: transparent; the others opaque
    painter = QPainter(result)
    try:
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        painter.drawImage(0, 0, mask.convertToFormat(QImage.Format.Format_ARGB32))
    finally:
        painter.end()
    return result


def effects_of(profile: Profile) -> Effects:
    """The effects the profile turns on, checked. Raises ValueError for a value below 0, an opacity outside 0 to 100, or a picture
    that is not chosen or cannot be read; a value of an option that is off is not checked."""
    shadow = None
    if profile.flag("shadow_on"):
        shadow = Shadow(QColor(profile.text("shadow_colour")), _share(profile, "shadow_opacity"), profile.whole("shadow_offset"),
                        profile.flag("shadow_contour"))
    watermark = None
    if profile.flag("watermark_on"):
        image = _without_colour(_picture(profile, "watermark_on", "watermark_image"), QColor(profile.text("watermark_transparent_colour")))
        watermark = Watermark(image, _share(profile, "watermark_opacity"), profile.text("watermark_position"))
    return Effects(
        outline=QColor(profile.text("outline_colour")) if profile.flag("outline_on") else None,
        outline_px=_not_below_zero(profile, "outline_px") if profile.flag("outline_on") else 0,
        white_border_px=_not_below_zero(profile, "white_border_px") if profile.flag("white_border_on") else 0,
        shadow=shadow,
        greyscale=profile.flag("greyscale"),
        outside_border=QColor(profile.text("outside_border_colour")) if profile.flag("outside_border_on") else None,
        corners=Corners(profile.text("cut_corners_template")) if profile.flag("cut_corners") else None,
        background=_picture(profile, "background_image_on", "background_image") if profile.flag("background_image_on") else None,
        watermark=watermark,
        zoom_small=profile.flag("zoom_small_pictures"),
    )


def tile_path(left: float, top: float, width: float, height: float, corners: Corners | None) -> QPainterPath:
    """The shape of a tile: a rectangle, with the corners of the template cut off straight (D-025)."""
    path = QPainterPath()
    points = tile_corners(left, top, width, height, corners)
    path.addPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
    path.closeSubpath()
    return path


def _scale(image: QImage, room_width: float, room_height: float, cover: bool, zoom_small: bool) -> float:
    """The scale of a picture in its room: down to cover (or fit) the room when larger; up to it when smaller only with zoom."""
    width_scale, height_scale = room_width / image.width(), room_height / image.height()
    needed = max(width_scale, height_scale) if cover else min(width_scale, height_scale)
    return needed if needed < 1 or zoom_small else 1.0


def draw_background(painter: QPainter, effects: Effects, width: int, height: int) -> None:
    """Your background: the picture over the background colour, centred on the sheet; a larger picture is scaled down to cover the
    sheet, a smaller one keeps its size, or with Zoom-in is scaled up to cover it."""
    image = effects.background
    if image is None:
        return
    scale = _scale(image, width, height, True, effects.zoom_small)
    drawn_width, drawn_height = image.width() * scale, image.height() * scale
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.drawImage(QRectF((width - drawn_width) / 2, (height - drawn_height) / 2, drawn_width, drawn_height), image)
    painter.restore()


OUTSIDE_BORDER_PX: int = 1  # the reference program draws the perimeter of the sheet as a line of one pixel (D-025)


def draw_outside_border(painter: QPainter, effects: Effects, width: int, height: int) -> None:
    """Outside border: a line of one pixel in the border's colour around the whole sheet, at its very edge, as the reference
    program draws it (D-025)."""
    if effects.outside_border is None or width <= 0 or height <= 0:
        return
    frame = QPainterPath()
    frame.addRect(QRectF(0, 0, width, height))
    inner_width, inner_height = width - 2 * OUTSIDE_BORDER_PX, height - 2 * OUTSIDE_BORDER_PX
    if inner_width > 0 and inner_height > 0:
        inner = QPainterPath()
        inner.addRect(QRectF(OUTSIDE_BORDER_PX, OUTSIDE_BORDER_PX, inner_width, inner_height))
        frame = frame.subtracted(inner)
    painter.fillPath(frame, effects.outside_border)


def draw_shadow(painter: QPainter, effects: Effects, left: int, top: int, width: int, height: int) -> None:
    """Drop Shadow: the tile's shape in the shadow colour, moved by the offset to the bottom right, or with Contour grown by the
    offset on every side; drawn before the tiles, so it shows only beside them."""
    shadow = effects.shadow
    if shadow is None:
        return
    if shadow.contour:
        path = tile_path(left - shadow.offset, top - shadow.offset, width + 2 * shadow.offset, height + 2 * shadow.offset,
                         effects.corners)
    else:
        path = tile_path(left + shadow.offset, top + shadow.offset, width, height, effects.corners)
    painter.save()
    painter.setOpacity(shadow.opacity)
    painter.fillPath(path, shadow.colour)
    painter.restore()


def _edge(painter: QPainter, colour: QColor, left: int, top: int, width: int, height: int, corners: Corners | None, inset: int,
          thickness: int) -> None:
    """A band of this thickness just inside the tile's edge, from inset pixels in; it follows a cut corner."""
    if thickness <= 0 or width - 2 * inset <= 0 or height - 2 * inset <= 0:
        return
    outer = tile_path(left + inset, top + inset, width - 2 * inset, height - 2 * inset, corners)
    inside = inset + thickness
    if width - 2 * inside > 0 and height - 2 * inside > 0:
        outer = outer.subtracted(tile_path(left + inside, top + inside, width - 2 * inside, height - 2 * inside, corners))
    painter.fillPath(outer, colour)


def draw_tile_edges(painter: QPainter, effects: Effects, left: int, top: int, width: int, height: int) -> None:
    """The outline at the tile's very edge and the white border just inside it, both inside the tile."""
    outline = effects.outline_px if effects.outline is not None else 0
    _edge(painter, QColor(WHITE_BORDER_COLOUR), left, top, width, height, effects.corners, outline, effects.white_border_px)
    if effects.outline is not None:
        _edge(painter, effects.outline, left, top, width, height, effects.corners, 0, outline)


def draw_watermark(painter: QPainter, effects: Effects, width: int, height: int, margin: int) -> None:
    """Watermark: the picture over the whole sheet in the chosen corner, inside the margin, at its opacity; a picture larger than
    the room inside the margin is scaled down to fit it, a smaller one keeps its size, or with Zoom-in is scaled up to fit it."""
    watermark = effects.watermark
    room_width, room_height = width - 2 * max(0, margin), height - 2 * max(0, margin)
    if watermark is None or room_width <= 0 or room_height <= 0:
        return
    scale = _scale(watermark.image, room_width, room_height, False, effects.zoom_small)
    drawn_width, drawn_height = watermark.image.width() * scale, watermark.image.height() * scale
    left = width - max(0, margin) - drawn_width if at_right(watermark.corner) else max(0, margin)
    top = height - max(0, margin) - drawn_height if not at_top(watermark.corner) else max(0, margin)
    painter.save()
    painter.setOpacity(watermark.opacity)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.drawImage(QRectF(left, top, drawn_width, drawn_height), watermark.image)
    painter.restore()
