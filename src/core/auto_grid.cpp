// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/auto_grid.h"

#include "core/texts.h"

#include <algorithm>
#include <cmath>

// --- Version ------------------------------------------------------------
// auto_grid.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

namespace {

constexpr double RoundingAllowance = 1e-9;  // 9 x √(16/9) is exactly 12, but a computer may get 11.999999999

using Size = std::pair<qint64, qint64>;

Size space(const SheetRules &rules)
{
    const qint64 width = rules.sheetMaxWidth - 2 * rules.margin;
    const qint64 height = rules.sheetMaxHeight - 2 * rules.margin - rules.headerHeight;
    if (width < 1 || height < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the margin and the header leave no room for thumbnails on a sheet of this size")));
    return {width, height};
}

// The largest thumbnail at the video's shape for this grid; 0 x 0 when it does not fit
Size thumbnail(qint64 columns, qint64 rows, double aspect, const Size &room, const SheetRules &rules)
{
    const double widthByColumns = double(room.first - (columns - 1) * rules.gapWidth) / double(columns);
    const double heightByRows = double(room.second - (rows - 1) * rules.gapHeight) / double(rows);
    const double width = std::floor(std::min(widthByColumns, heightByRows * aspect));
    const double height = std::floor(width / aspect);
    if (width < 1 || height < 1)
        return {0, 0};
    return {qint64(width), qint64(height)};
}

// The most columns and rows that can hold thumbnails of at least 1 x 1 pixel
Size mostPlaces(const SheetRules &rules)
{
    const Size room = space(rules);
    return {(room.first + rules.gapWidth) / (1 + rules.gapWidth), (room.second + rules.gapHeight) / (1 + rules.gapHeight)};
}

Grid withoutEmptyPlaces(const Grid &grid, const SheetRules &rules)
{
    const Size room = space(rules);
    return {std::max(grid.columns, (room.first + rules.gapWidth) / (grid.thumbnailWidth + rules.gapWidth)),
            std::max(grid.rows, (room.second + rules.gapHeight) / (grid.thumbnailHeight + rules.gapHeight)),
            grid.thumbnailWidth, grid.thumbnailHeight};
}

// The most rows whose grid still holds a thumbnail of 1 x 1 pixel, found by halving: tiles only shrink as rows grow
qint64 mostFittingRows(double aspect, const SheetRules &rules)
{
    qint64 low = 1;
    qint64 high = std::max<qint64>(1, mostPlaces(rules).second);
    while (low < high) {
        const qint64 middle = (low + high + 1) / 2;
        if (gridOfRows(middle, aspect, rules).thumbnailWidth >= 1)
            low = middle;
        else
            high = middle - 1;
    }
    return low;
}

}  // namespace

void checkSheetRules(const SheetRules &rules)
{
    if (rules.gapWidth < 0 || rules.gapHeight < 0 || rules.margin < 0 || rules.headerHeight < 0)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "a gap, the margin or the header is below zero")));
}

std::pair<qint64, qint64> largestSpace(const SheetRules &rules)
{
    const qint64 width = rules.sheetMaxWidth - 2 * rules.margin;
    const qint64 height = rules.sheetMaxHeight - 2 * rules.margin - rules.headerHeight;
    if (width < 1 || height < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the margin and the header leave no room for thumbnails on a sheet of the largest size")));
    return {width, height};
}

Grid gridOfRows(qint64 rows, double aspect, const SheetRules &rules)
{
    const Size room = space(rules);
    const double height = double(room.second - (rows - 1) * rules.gapHeight) / double(rows);
    const double fit = height > 0 ? double(room.first + rules.gapWidth) / (height * aspect + double(rules.gapWidth)) : 0.0;
    const qint64 most = mostPlaces(rules).first;
    double columns = std::floor(fit);
    if (fit - columns >= rules.extraColumnPercent / 100)
        columns += 1;
    const qint64 count = std::max<qint64>(1, qint64(std::min(columns, double(most))));
    const Size tile = thumbnail(count, rows, aspect, room, rules);
    return {count, rows, tile.first, tile.second};
}

qint64 framesNeeded(double spanSeconds, const SheetRules &rules)
{
    if (rules.maxSecondsBetweenFrames <= 0 || !std::isfinite(rules.maxSecondsBetweenFrames))
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the longest time between frames must be above zero")));
    const double byLength = std::ceil(std::max(0.0, spanSeconds) / rules.maxSecondsBetweenFrames);
    return std::max<qint64>(1, qint64(std::min(byLength, 1e18)));
}

qint64 rowsForShape(qint64 squareRows, double aspect)
{
    return std::max<qint64>(1, qint64(std::min(std::floor(double(squareRows) * std::sqrt(aspect) + RoundingAllowance), 1e18)));
}

Grid automaticGrid(double spanSeconds, double aspect, const SheetRules &rules, std::optional<qint64> atLeast)
{
    if (!std::isfinite(aspect) || aspect <= 0)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the shape of the video is unknown")));
    checkSheetRules(rules);
    const QString fewest = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Fewest rows for a square video"));
    if (rules.fewestRowsSquare < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} must be at least 1"), {{"name", fewest}}));
    if (rules.mostRowsSquare < rules.fewestRowsSquare)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} must be at least {other}"),
                                   {{"name", translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Most rows for a square video"))}, {"other", fewest}}));
    const qint64 count = atLeast ? *atLeast : framesNeeded(spanSeconds, rules);
    const qint64 fitting = mostFittingRows(aspect, rules);
    qint64 low = std::min(rowsForShape(rules.fewestRowsSquare, aspect), fitting);
    qint64 high = atLeast ? fitting : std::min(std::max(low, rowsForShape(rules.mostRowsSquare, aspect)), fitting);
    while (low < high) {  // more rows give more places
        const qint64 middle = (low + high) / 2;
        if (gridOfRows(middle, aspect, rules).frames() >= count)
            high = middle;
        else
            low = middle + 1;
    }
    const Grid grid = gridOfRows(low, aspect, rules);
    if (grid.thumbnailWidth < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "not even one thumbnail fits on a sheet of this size")));
    return withoutEmptyPlaces(grid, rules);
}

std::pair<qint64, qint64> sheetSize(const Grid &grid, const SheetRules &rules)
{
    return {2 * rules.margin + grid.columns * grid.thumbnailWidth + (grid.columns - 1) * rules.gapWidth,
            2 * rules.margin + rules.headerHeight + grid.rows * grid.thumbnailHeight + (grid.rows - 1) * rules.gapHeight};
}

}  // namespace thumbnails
