// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "drawing/sheet.h"

#include "core/header_text.h"

#include <QFontMetrics>
#include <QPainter>

#include <algorithm>
#include <cmath>
#include <limits>

// --- Version ------------------------------------------------------------
// sheet.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr int TimeInset = 3;  // pixels between the time and the edges of its thumbnail

// The width of the pen; half of it shows outside the letters
double contourWidth(const Profile &profile)
{
    if (!profile.flag("time_contour_on"_L1))
        return 0;
    const QString contour = profile.text("time_contour"_L1);
    return contour == "contour_1"_L1 ? 2.0 : contour == "contour_2"_L1 ? 3.5 : 5.0;
}

// It keeps using the bytes of the frame, which must stay
QImage imageOf(const Frame &frame)
{
    return QImage(reinterpret_cast<const uchar *>(frame.rgb.constData()), frame.width, frame.height, qsizetype(frame.width) * 3, QImage::Format_RGB888);
}

void drawTime(QPainter &painter, const Profile &profile, const QRect &tile, double seconds)
{
    const QString text = clockText(seconds);
    const std::optional<QFont> font = timeFont(profile, tile.width(), text);
    if (!font)
        return;
    const QFontMetrics metrics(*font);
    const QString corner = profile.text("time_corner"_L1);
    const int left = isAtRight(corner) ? tile.left() + tile.width() - TimeInset - metrics.horizontalAdvance(text) : tile.left() + TimeInset;
    const int baseline = isAtTop(corner) ? tile.top() + TimeInset + metrics.ascent() : tile.top() + tile.height() - TimeInset - metrics.descent();
    QPainterPath path;
    path.addText(QPointF(left, baseline), *font, text);
    painter.save();
    painter.setClipRect(tile);
    painter.setOpacity(std::clamp(profile.whole("time_opacity"_L1), 0, 100) / 100.0);
    if (const double contour = contourWidth(profile); contour > 0)
        painter.strokePath(path, QPen(QColor(profile.text("time_contour_colour"_L1)), contour, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
    painter.fillPath(path, QColor(profile.text("time_colour"_L1)));
    painter.restore();
}

// Rounded down, also below zero, as the sheets always had it
int half(int number)
{
    return int(std::floor(number / 2.0));
}

void drawFrame(QPainter &painter, const Effects &effects, const Frame &frame, const QRect &tile)
{
    QImage image = imageOf(frame);
    if (effects.greyscale)
        image = image.convertToFormat(QImage::Format_Grayscale8);
    const QPoint corner(tile.left() + half(tile.width() - frame.width), tile.top() + half(tile.height() - frame.height));
    if (!effects.corners) {
        painter.drawImage(corner, image);
        return;
    }
    QBrush brush(image);
    brush.setTransform(QTransform::fromTranslate(corner.x(), corner.y()));
    const QPainterPath whole = tilePath(QRectF(corner, QSizeF(frame.width, frame.height)), {});
    painter.fillPath(tilePath(tile, effects.corners).intersected(whole), brush);
}

void drawTile(QPainter &painter, const Profile &profile, const Effects &effects, const Frame &frame, const QRect &tile, const std::optional<QColor> &bars)
{
    if (bars)
        painter.fillPath(tilePath(tile, effects.corners), *bars);
    drawFrame(painter, effects, frame, tile);
    drawTileEdges(painter, effects, tile);
    if (profile.flag("time_on"_L1))
        drawTime(painter, profile, tile, frame.seconds);
}

QRect rectOf(const Place &place, int left, int top)
{
    return QRect(left + int(place.left), top + int(place.top), int(place.width), int(place.height));
}

void drawHeader(QPainter &painter, const SheetLayout &layout, const Profile &profile, int width, const QString &stamp)
{
    const int margin = int(layout.rules.margin);
    const int band = stamp.isEmpty() ? 0 : stampBand(profile);
    painter.setFont(headerFont(profile));
    painter.setPen(QColor(profile.text("header_colour"_L1)));
    if (!layout.lines.isEmpty()) {
        const QString position = profile.text("header_position"_L1);
        const int spacing = QFontMetrics(headerFont(profile)).lineSpacing();
        const int underGrid = gridTop(layout, profile, stamp) + int(layout.grid.rows * layout.grid.thumbnailHeight)
            + int((layout.grid.rows - 1) * layout.rules.gapHeight) + margin;
        const int top = isAtTop(position) ? margin + band : underGrid;
        const Qt::Alignment side = isAtRight(position) ? Qt::AlignRight : Qt::AlignLeft;
        for (int number = 0; number < layout.lines.size(); ++number)
            painter.drawText(margin, top + number * spacing, width - 2 * margin, spacing, int(side | Qt::AlignVCenter), layout.lines[number]);
    }
    if (!stamp.isEmpty())
        painter.drawText(margin, margin, width - 2 * margin, band, int(Qt::AlignRight | Qt::AlignVCenter), stamp);
}

}  // namespace

int gridTop(const SheetLayout &layout, const Profile &profile, const QString &stamp)
{
    const int band = stamp.isEmpty() ? 0 : stampBand(profile);
    const bool headerOnTop = isAtTop(profile.text("header_position"_L1));
    return int(layout.rules.margin) + band + (headerOnTop ? int(layout.rules.headerHeight) - band : 0);
}

std::vector<Place> SheetLayout::places() const
{
    return tilePlaces(grid, special ? &*special : nullptr, rules.gapWidth, rules.gapHeight);
}

QStringList headerLines(const Video &video, const VideoInfo &info, const Profile &profile)
{
    return filledLines(profile.text("header_template"_L1), variableValues(video, info, profile.flag("thousands_with_spaces"_L1)));
}

QFont headerFont(const Profile &profile)
{
    QFont font(profile.text("header_font"_L1));
    font.setPixelSize(std::max(1, profile.whole("header_font_size"_L1)));
    font.setBold(profile.flag("header_bold"_L1));
    return font;
}

int stampBand(const Profile &profile)
{
    return QFontMetrics(headerFont(profile)).lineSpacing();
}

int headerHeight(const QStringList &lines, const Profile &profile)
{
    return lines.isEmpty() ? 0 : int(lines.size()) * stampBand(profile) + std::max(0, profile.whole("margin"_L1));
}

std::optional<QFont> timeFont(const Profile &profile, int thumbnailWidth, const QString &text)
{
    QFont font(profile.text("time_font"_L1));
    font.setBold(profile.flag("time_bold"_L1));
    const double limit = double(thumbnailWidth) * profile.whole("time_max_width_percent"_L1) / 100;
    int size = profile.whole("time_font_size"_L1);
    while (size >= 1) {
        font.setPixelSize(size);
        const int width = QFontMetrics(font).horizontalAdvance(text);
        if (width <= limit)
            return font;
        size = std::min(size - 1, int(std::floor(size * limit / width)));
    }
    return {};
}

QImage sheetPicture(qint64 width, qint64 height)
{
    constexpr qint64 LargestSide = std::numeric_limits<int>::max();
    QImage image;
    if (width <= LargestSide && height <= LargestSide)
        image = QImage(int(width), int(height), QImage::Format_RGB32);
    if (image.isNull())
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "a sheet of {width} x {height} pixels is too large to make on this computer"),
                                   {{"width", QString::number(width)}, {"height", QString::number(height)}}));
    return image;
}

QImage drawSheet(const SheetLayout &layout, const Frames &frames, const Profile &profile, const Effects &effects, const QString &stamp,
                 const std::optional<QColor> &bars)
{
    const auto [width, height] = sheetSize(layout.grid, layout.rules);
    QImage image = sheetPicture(width, height);
    image.fill(QColor(profile.text("background_colour"_L1)));
    QPainter painter(&image);
    painter.setRenderHint(QPainter::Antialiasing);
    painter.setRenderHint(QPainter::TextAntialiasing);
    drawBackground(painter, effects, image.size());
    drawOutsideBorder(painter, effects, image.size());
    drawHeader(painter, layout, profile, image.width(), stamp);
    const int margin = int(layout.rules.margin);
    const int top = gridTop(layout, profile, stamp);
    const std::vector<Place> places = layout.places();
    const size_t count = std::min(places.size(), frames.size());
    // Every shadow before every tile, so a shadow never covers the tile beside it
    for (size_t at = 0; at < count; ++at) {
        if (frames[at])
            drawShadow(painter, effects, rectOf(places[at], margin, top));
    }
    for (size_t at = 0; at < count; ++at) {
        if (frames[at])
            drawTile(painter, profile, effects, *frames[at], rectOf(places[at], margin, top), bars);
    }
    drawWatermark(painter, effects, image.size(), margin);
    return image;
}

std::vector<FrameMark> frameMarks(const SheetLayout &layout, const Frames &frames, const Profile &profile, const QString &stamp)
{
    const std::vector<Place> places = layout.places();
    const int top = gridTop(layout, profile, stamp);
    std::vector<FrameMark> marks;
    for (size_t at = 0; at < std::min(places.size(), frames.size()); ++at) {
        const Place &place = places[at];
        if (frames[at])
            marks.push_back({layout.rules.margin + place.left, top + place.top, place.width, place.height, frames[at]->seconds});
    }
    return marks;
}

QImage drawShot(const Frame &frame, const Profile &profile, const Effects &effects, bool withEffects, bool withWatermark, const QSize &tile,
                const std::optional<QColor> &bars)
{
    if (!withEffects && !(withWatermark && effects.watermark))
        return imageOf(frame).copy();
    const QSize own(frame.width, frame.height);
    const QSize size = withEffects ? tile.expandedTo(own) : own;
    QImage shot = sheetPicture(size.width(), size.height());
    shot.fill(QColor(profile.text("background_colour"_L1)));
    QPainter painter(&shot);
    painter.setRenderHint(QPainter::Antialiasing);
    painter.setRenderHint(QPainter::TextAntialiasing);
    if (withEffects)
        drawTile(painter, profile, effects, frame, QRect(QPoint(0, 0), size), bars);
    else
        painter.drawImage(0, 0, imageOf(frame));
    if (withWatermark)
        drawWatermark(painter, effects, size, 0);
    return shot;
}

}  // namespace thumbnails
