// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QtTypes>

#include <optional>
#include <utility>

// --- Version ------------------------------------------------------------
// auto_grid.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The Automatic grid (D-003) and the size of a sheet (D-006).
namespace thumbnails {

struct SheetRules {
    qint64 sheetMaxWidth = 0;
    qint64 sheetMaxHeight = 0;
    qint64 margin = 0;
    qint64 headerHeight = 0;  // what the header takes on the sheet, 0 without a header
    qint64 gapWidth = 0;
    qint64 gapHeight = 0;
    double maxSecondsBetweenFrames = 60;
    qint64 fewestRowsSquare = 3;  // the rows of the smallest grid for a square video; another shape gets this times √shape
    qint64 mostRowsSquare = 9;
    double extraColumnPercent = 25;  // a column more when at least this share of a tile's width is left over
};

struct Grid {
    qint64 columns = 0;
    qint64 rows = 0;
    qint64 thumbnailWidth = 0;
    qint64 thumbnailHeight = 0;

    qint64 frames() const { return columns * rows; }
    bool operator==(const Grid &) const = default;
};

// Refuses a gap, margin or header below zero, for every kind of grid
void checkSheetRules(const SheetRules &rules);
// The room for thumbnails on a sheet of the largest size, inside the margin and under the header
std::pair<qint64, qint64> largestSpace(const SheetRules &rules);
Grid gridOfRows(qint64 rows, double aspect, const SheetRules &rules);
qint64 framesNeeded(double spanSeconds, const SheetRules &rules);
// The rows of a square video times √shape, rounded down, at least one
qint64 rowsForShape(qint64 squareRows, double aspect);
// The first grid, row by row, that holds the frames; with atLeast it holds that many, the most rows not counting (D-024)
Grid automaticGrid(double spanSeconds, double aspect, const SheetRules &rules, std::optional<qint64> atLeast = {});
std::pair<qint64, qint64> sheetSize(const Grid &grid, const SheetRules &rules);

}  // namespace thumbnails
