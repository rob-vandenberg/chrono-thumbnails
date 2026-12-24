// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/auto_grid.h"

// --- Version ------------------------------------------------------------
// simple_grid.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The Fixed layout (D-022): a grid of columns by rows of the profile's tile width.
namespace thumbnails {

enum class TileHeight {
    AsOriginal,  // the video's own size; the tile width is not used
    FitScreen,   // the largest tiles at the video's shape whose sheet fits the largest sheet
    Force16To9,  // the tile width x 9 / 16
    Auto,        // from the video's own shape
    Typed,       // as typed; the frame is stretched to it
};

struct SimpleGridRules {
    qint64 columns = 0;
    qint64 rows = 0;
    qint64 tileWidth = 0;
    TileHeight height = TileHeight::Auto;
    qint64 tileHeight = 0;         // for Typed; below 1 the height comes from the video's shape
    bool fitScreenShape = false;   // the tiles are laid out again to come closest to the screen's shape
    bool swapForVertical = false;  // for a vertical video the tile width is the tile's height
    bool stepped = false;          // one frame every so many seconds: FitScreen then fits the width only
};

// True for a video of 16:9, within 1%
bool isWide(qint64 width, qint64 height);
Grid simpleGrid(qint64 videoWidth, qint64 videoHeight, const SimpleGridRules &simple, const SheetRules &sheet);
// The rows follow the steps, never more than asked for and never fewer than one (D-024)
SimpleGridRules fewerRows(const SimpleGridRules &simple, qint64 places);
// Rows are added until the grid holds the places (D-024)
SimpleGridRules extended(const SimpleGridRules &simple, qint64 places);

}  // namespace thumbnails
