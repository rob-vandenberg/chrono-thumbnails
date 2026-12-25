// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "drawing/effects.h"

#include <QDir>
#include <QPainter>

#include <algorithm>

// --- Version ------------------------------------------------------------
// effects.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

QString nameOf(QLatin1StringView key)
{
    return fieldOf(key)->name();
}

int notBelowZero(const Profile &profile, QLatin1StringView key)
{
    const int value = profile.whole(key);
    if (value < 0)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{label} must be 0 or more, not {value}"),
                                    {{"label", nameOf(key)}, {"value", QString::number(value)}}));
    return value;
}

double shareOf(const Profile &profile, QLatin1StringView key)
{
    const int value = profile.whole(key);
    if (value < 0 || value > 100)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{label} must be from 0 to 100, not {value}"),
                                    {{"label", nameOf(key)}, {"value", QString::number(value)}}));
    return value / 100.0;
}

QImage chosenPicture(const Profile &profile, QLatin1StringView onKey, QLatin1StringView pathKey)
{
    const QString text = profile.text(pathKey).trimmed();
    if (text.isEmpty())
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{label}: no picture is chosen"), {{"label", nameOf(onKey)}}));
    PictureReader reader(QDir::fromNativeSeparators(text));
    const QImage image = reader.readUpright();
    if (image.isNull())
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{label}: the picture {text} cannot be read ({errorString})"),
                                    {{"label", nameOf(onKey)}, {"text", text}, {"errorString", reader.errorString()}}));
    return image;
}

QImage withoutColour(const QImage &image, const QColor &colour)
{
    QImage result = image.convertToFormat(QImage::Format_ARGB32);
    const QRgb gone = colour.rgb();
    for (int row = 0; row < result.height(); ++row) {
        QRgb *line = reinterpret_cast<QRgb *>(result.scanLine(row));
        std::replace(line, line + result.width(), gone, qRgba(0, 0, 0, 0));
    }
    return result;
}

Corners cornersOf(const QString &name)
{
    return name == "top_left"_L1             ? Corners::TopLeft
        : name == "top_right"_L1             ? Corners::TopRight
        : name == "bottom_right"_L1          ? Corners::BottomRight
        : name == "bottom_left"_L1           ? Corners::BottomLeft
        : name == "tl_br"_L1               ? Corners::TopLeftBottomRight
                                             : Corners::TopRightBottomLeft;
}

// Down to cover or fit its room when the picture is larger; up to it when it is smaller only with zoom
double scaleOf(const QImage &image, const QSizeF &room, bool cover, bool zoomSmall)
{
    const double across = room.width() / image.width();
    const double down = room.height() / image.height();
    const double needed = cover ? std::max(across, down) : std::min(across, down);
    return needed < 1 || zoomSmall ? needed : 1;
}

void drawEdge(QPainter &painter, const QColor &colour, const QRect &tile, const std::optional<Corners> &corners, int inset, int thickness)
{
    const auto insideBy = [&tile](int pixels) { return QRectF(tile).adjusted(pixels, pixels, -pixels, -pixels); };
    if (thickness <= 0 || insideBy(inset).isEmpty())
        return;
    QPainterPath band = tilePath(insideBy(inset), corners);
    if (!insideBy(inset + thickness).isEmpty())
        band = band.subtracted(tilePath(insideBy(inset + thickness), corners));
    painter.fillPath(band, colour);
}

}  // namespace

PictureReader::PictureReader(const QString &path) : m_file(path)
{
    QImageReader::setAllocationLimit(0);
    if (disk::hasOldLetters(path) && m_file.open(QIODevice::ReadOnly))
        m_reader.setDevice(&m_file);
    else
        m_reader.setFileName(path);
}

QImage PictureReader::readUpright()
{
    m_reader.setAutoTransform(true);
    return m_reader.read();
}

Effects effectsOf(const Profile &profile)
{
    const auto colour = [&profile](QLatin1StringView key) { return QColor(profile.text(key)); };
    Effects effects;
    if (profile.flag("outline_on"_L1)) {
        effects.outline = colour("outline_colour"_L1);
        effects.outlinePixels = notBelowZero(profile, "outline_px"_L1);
    }
    if (profile.flag("white_border_on"_L1))
        effects.whiteBorderPixels = notBelowZero(profile, "white_border_px"_L1);
    if (profile.flag("shadow_on"_L1))
        effects.shadow = Shadow{colour("shadow_colour"_L1), shareOf(profile, "shadow_opacity"_L1), profile.whole("shadow_offset"_L1),
                                profile.flag("shadow_contour"_L1)};
    effects.greyscale = profile.flag("greyscale"_L1);
    if (profile.flag("outside_border_on"_L1))
        effects.outsideBorder = colour("outside_border_colour"_L1);
    if (profile.flag("cut_corners"_L1))
        effects.corners = cornersOf(profile.text("cut_corners_template"_L1));
    if (profile.flag("background_image_on"_L1))
        effects.background = chosenPicture(profile, "background_image_on"_L1, "background_image"_L1);
    if (profile.flag("watermark_on"_L1))
        effects.watermark = Watermark{withoutColour(chosenPicture(profile, "watermark_on"_L1, "watermark_image"_L1),
                                                    colour("watermark_transparent_colour"_L1)),
                                      shareOf(profile, "watermark_opacity"_L1), profile.text("watermark_position"_L1)};
    effects.zoomSmall = profile.flag("zoom_small_pictures"_L1);
    return effects;
}

QPainterPath tilePath(const QRectF &tile, const std::optional<Corners> &corners)
{
    QPainterPath path;
    path.addPolygon(tileCorners(tile.left(), tile.top(), tile.width(), tile.height(), corners));
    path.closeSubpath();
    return path;
}

void drawBackground(QPainter &painter, const Effects &effects, const QSize &sheet)
{
    if (!effects.background)
        return;
    const QSizeF drawn = QSizeF(effects.background->size()) * scaleOf(*effects.background, sheet, true, effects.zoomSmall);
    painter.save();
    painter.setRenderHint(QPainter::SmoothPixmapTransform);
    painter.drawImage(QRectF(QPointF((sheet.width() - drawn.width()) / 2, (sheet.height() - drawn.height()) / 2), drawn), *effects.background);
    painter.restore();
}

void drawOutsideBorder(QPainter &painter, const Effects &effects, const QSize &sheet)
{
    if (!effects.outsideBorder || sheet.isEmpty())
        return;
    QPainterPath border;
    border.addRect(QRectF(QPointF(0, 0), sheet));
    const QRectF inside = QRectF(QPointF(0, 0), sheet).adjusted(1, 1, -1, -1);
    if (!inside.isEmpty()) {
        QPainterPath inner;
        inner.addRect(inside);
        border = border.subtracted(inner);
    }
    painter.fillPath(border, *effects.outsideBorder);
}

void drawShadow(QPainter &painter, const Effects &effects, const QRect &tile)
{
    if (!effects.shadow)
        return;
    const int offset = effects.shadow->offset;
    const QRectF shape = effects.shadow->contour ? QRectF(tile).adjusted(-offset, -offset, offset, offset) : QRectF(tile).translated(offset, offset);
    painter.save();
    painter.setOpacity(effects.shadow->opacity);
    painter.fillPath(tilePath(shape, effects.corners), effects.shadow->colour);
    painter.restore();
}

void drawTileEdges(QPainter &painter, const Effects &effects, const QRect &tile)
{
    drawEdge(painter, Qt::white, tile, effects.corners, effects.outlinePixels, effects.whiteBorderPixels);
    if (effects.outline)
        drawEdge(painter, *effects.outline, tile, effects.corners, 0, effects.outlinePixels);
}

void drawWatermark(QPainter &painter, const Effects &effects, const QSize &sheet, int margin)
{
    const double edge = std::max(0, margin);
    const QSizeF room(sheet.width() - 2 * edge, sheet.height() - 2 * edge);
    if (!effects.watermark || room.width() <= 0 || room.height() <= 0)
        return;
    const Watermark &watermark = *effects.watermark;
    const QSizeF drawn = QSizeF(watermark.image.size()) * scaleOf(watermark.image, room, false, effects.zoomSmall);
    const double left = isAtRight(watermark.corner) ? sheet.width() - edge - drawn.width() : edge;
    const double top = isAtTop(watermark.corner) ? edge : sheet.height() - edge - drawn.height();
    painter.save();
    painter.setOpacity(watermark.opacity);
    painter.setRenderHint(QPainter::SmoothPixmapTransform);
    painter.drawImage(QRectF(QPointF(left, top), drawn), watermark.image);
    painter.restore();
}

}  // namespace thumbnails
