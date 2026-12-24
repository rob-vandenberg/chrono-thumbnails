// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/auto_grid.h"
#include "core/sheet_block.h"
#include "core/special_grid.h"
#include "drawing/effects.h"
#include "engine/grab.h"

#include <QFont>

// --- Version ------------------------------------------------------------
// sheet.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Draws a thumbnail sheet on a picture, so it works in any thread and without a screen (D-003, D-004, D-006).
namespace thumbnails {

struct SheetLayout {
    Grid grid;
    SheetRules rules;
    QStringList lines;                     // of the header
    std::optional<SpecialLayout> special;  // the tiles of a Mosaic on the cells of the grid

    // Where the frames go, from the top left corner of the thumbnails
    std::vector<Place> places() const;
};

QStringList headerLines(const Video &video, const VideoInfo &info, const Profile &profile);
QFont headerFont(const Profile &profile);
// The lines and the margin between them and the thumbnails; 0 without lines
int headerHeight(const QStringList &lines, const Profile &profile);
// The line a part of a video with several sheets keeps free for its stamp, [001 / 003]
int stampBand(const Profile &profile);
// The font of the profile, smaller when the text would take more than its share of the width; nothing when none fits
std::optional<QFont> timeFont(const Profile &profile, int thumbnailWidth, const QString &text);

// The first line of the thumbnails: under the margin, the line of the stamp, and a header that stands on top
int gridTop(const SheetLayout &layout, const Profile &profile, const QString &stamp = {});

// An empty picture; throws GridError when this computer cannot hold it
QImage sheetPicture(qint64 width, qint64 height);

// A frame per place, in the order of the places; a place without one stays background
using Frames = std::vector<std::optional<Frame>>;

// The bars fill the room a frame leaves in its tile; without them the background shows there
QImage drawSheet(const SheetLayout &layout, const Frames &frames, const Profile &profile, const Effects &effects, const QString &stamp = {},
                 const std::optional<QColor> &bars = {});
// Where every frame stands in the drawn sheet, and its moment
std::vector<FrameMark> frameMarks(const SheetLayout &layout, const Frames &frames, const Profile &profile, const QString &stamp = {});

// One frame as a picture of its own (D-027). With the effects it is the whole tile, as on the sheet
QImage drawShot(const Frame &frame, const Profile &profile, const Effects &effects, bool withEffects, bool withWatermark, const QSize &tile,
                const std::optional<QColor> &bars);

}  // namespace thumbnails
