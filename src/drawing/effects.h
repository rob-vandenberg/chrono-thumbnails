// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/profile.h"
#include "core/disk_files.h"
#include "core/sheet_shape.h"

#include <QColor>
#include <QImage>
#include <QImageReader>
#include <QPainterPath>
#include <QRect>

#include <memory>
#include <optional>

class QPainter;

// --- Version ------------------------------------------------------------
// effects.h 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The tile effects and the background of a sheet (D-025). They are read and checked once per video, before any frame is taken.
namespace thumbnails {

struct Shadow {
    QColor colour;
    double opacity = 1;
    int offset = 0;
    bool contour = false;  // around the whole tile instead of behind it to the bottom right
};

struct Watermark {
    QImage image;  // its transparency colour is transparent already
    double opacity = 1;
    QString corner;
};

struct Effects {
    std::optional<QColor> outline;
    int outlinePixels = 0;
    int whiteBorderPixels = 0;  // 0 when it is off
    std::optional<Shadow> shadow;
    bool greyscale = false;
    std::optional<QColor> outsideBorder;
    std::optional<Corners> corners;
    std::optional<QImage> background;
    std::optional<Watermark> watermark;
    bool zoomSmall = false;  // a picture smaller than its room is scaled up
};

// Throws ValueError for a value outside its range, or a picture that is not chosen or cannot be read
Effects effectsOf(const Profile &profile);
// Reads a picture of any size: Qt itself refuses the ones over 256 MB
class PictureReader {
public:
    explicit PictureReader(const QString &path);
    // As the camera held it
    QImage readUpright();
    QImage read() { return m_reader.read(); }
    QString text(const QString &key) const { return m_reader.text(key); }
    QString errorString() const { return m_reader.errorString(); }

private:
    disk::File m_file;  // for a name Qt cannot open; the reader goes before it
    QImageReader m_reader;
};

QPainterPath tilePath(const QRectF &tile, const std::optional<Corners> &corners);
void drawBackground(QPainter &painter, const Effects &effects, const QSize &sheet);
void drawOutsideBorder(QPainter &painter, const Effects &effects, const QSize &sheet);
void drawShadow(QPainter &painter, const Effects &effects, const QRect &tile);
// The outline at the edge of the tile, and the white border just inside it
void drawTileEdges(QPainter &painter, const Effects &effects, const QRect &tile);
void drawWatermark(QPainter &painter, const Effects &effects, const QSize &sheet, int margin);

}  // namespace thumbnails
