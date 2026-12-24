// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/simple_grid.h"

#include "core/texts.h"

#include <algorithm>
#include <cmath>

// --- Version ------------------------------------------------------------
// simple_grid.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

namespace {

constexpr double WideShape = 16.0 / 9.0;
constexpr double WideTolerance = 0.01;  // so 854 x 480 and 1366 x 768 count as 16:9 too

using Size = std::pair<qint64, qint64>;

qint64 dividedUp(qint64 amount, qint64 by)
{
    return amount / by + (amount % by > 0 ? 1 : 0);
}

Size fitScreenTile(const SimpleGridRules &simple, double aspect, const SheetRules &sheet)
{
    const Size room = largestSpace(sheet);
    const double byColumns = (double(room.first) - double(simple.columns - 1) * double(sheet.gapWidth)) / double(simple.columns);
    const double byRows = (double(room.second) - double(simple.rows - 1) * double(sheet.gapHeight)) / double(simple.rows);
    const double width = std::floor(simple.stepped ? byColumns : std::min(byColumns, byRows * aspect));
    const double height = width >= 1 ? std::floor(width / aspect) : 0;
    if (width < 1 || height < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{columns} x {rows} tiles do not fit on a sheet of the largest size"),
                                   {{"columns", QString::number(simple.columns)}, {"rows", QString::number(simple.rows)}}));
    return {qint64(width), qint64(height)};
}

// The tile of the profile's tile width at this shape; swapped, the tile width is the tile's height
Size setTile(qint64 tileWidth, double shape, bool swapped)
{
    if (swapped)
        return {qint64(std::floor(double(tileWidth) * shape)), tileWidth};
    return {tileWidth, qint64(std::floor(double(tileWidth) / shape))};
}

double sheetShape(const Size &layout, const Size &tile, const SheetRules &sheet)
{
    const double width = 2.0 * double(sheet.margin) + double(layout.first) * double(tile.first)
        + double(layout.first - 1) * double(sheet.gapWidth);
    const double height = 2.0 * double(sheet.margin) + double(sheet.headerHeight) + double(layout.second) * double(tile.second)
        + double(layout.second - 1) * double(sheet.gapHeight);
    return width / height;
}

// The columns and rows whose sheet comes closest to the shape of the largest sheet, found by halving; no tile is lost
Size screenShaped(const SimpleGridRules &simple, const Size &tile, const SheetRules &sheet)
{
    if (sheet.sheetMaxWidth < 1 || sheet.sheetMaxHeight < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the largest sheet width and height must be above zero to fit the screen's shape")));
    const double screen = double(sheet.sheetMaxWidth) / double(sheet.sheetMaxHeight);
    const qint64 tiles = simple.columns * simple.rows;
    const auto layout = [tiles](qint64 columns) { return Size{columns, dividedUp(tiles, columns)}; };
    qint64 low = 1;
    qint64 high = tiles;
    while (low < high) {
        const qint64 middle = low + (high - low) / 2;
        if (sheetShape(layout(middle), tile, sheet) >= screen)
            high = middle;
        else
            low = middle + 1;
    }
    const auto distance = [&](const Size &grid) { return std::abs(std::log(sheetShape(grid, tile, sheet) / screen)); };
    if (low > 1 && distance(layout(low - 1)) <= distance(layout(low)))
        return layout(low - 1);
    return layout(low);
}

}  // namespace

bool isWide(qint64 width, qint64 height)
{
    return std::abs(double(width) / double(height) / WideShape - 1) <= WideTolerance;
}

Grid simpleGrid(qint64 videoWidth, qint64 videoHeight, const SimpleGridRules &simple, const SheetRules &sheet)
{
    if (videoWidth < 1 || videoHeight < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the size of the video is unknown")));
    checkSheetRules(sheet);
    if (simple.columns < 1 || simple.rows < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Columns and Rows must be at least 1")));
    const double aspect = double(videoWidth) / double(videoHeight);
    if (simple.height == TileHeight::AsOriginal)
        return {simple.columns, simple.rows, videoWidth, videoHeight};
    if (simple.height == TileHeight::FitScreen) {
        const Size tile = fitScreenTile(simple, aspect, sheet);
        return {simple.columns, simple.rows, tile.first, tile.second};
    }
    const QString tileWidthName = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Tile width"));
    if (simple.tileWidth < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} must be at least 1"), {{"name", tileWidthName}}));
    const bool swapped = simple.swapForVertical && videoHeight > videoWidth;
    Size tile;
    if (simple.height == TileHeight::Force16To9)
        tile = setTile(simple.tileWidth, swapped ? 1 / WideShape : WideShape, swapped);
    else if (simple.height == TileHeight::Typed && simple.tileHeight >= 1)
        tile = swapped ? Size{simple.tileHeight, simple.tileWidth} : Size{simple.tileWidth, simple.tileHeight};
    else
        tile = setTile(simple.tileWidth, aspect, swapped);
    if (tile.first < 1 || tile.second < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} {value} leaves a tile of less than 1 pixel for this video"),
                                   {{"name", tileWidthName}, {"value", QString::number(simple.tileWidth)}}));
    Size layout{simple.columns, simple.rows};
    if (simple.height == TileHeight::Auto && simple.fitScreenShape && !isWide(videoWidth, videoHeight))
        layout = screenShaped(simple, tile, sheet);
    return {layout.first, layout.second, tile.first, tile.second};
}

SimpleGridRules fewerRows(const SimpleGridRules &simple, qint64 places)
{
    SimpleGridRules result = simple;
    if (simple.columns >= 1)
        result.rows = std::max<qint64>(1, std::min(simple.rows, dividedUp(places, simple.columns)));
    return result;
}

SimpleGridRules extended(const SimpleGridRules &simple, qint64 places)
{
    SimpleGridRules result = simple;
    if (simple.columns >= 1)
        result.rows = std::max(simple.rows, dividedUp(places, simple.columns));
    return result;
}

}  // namespace thumbnails
