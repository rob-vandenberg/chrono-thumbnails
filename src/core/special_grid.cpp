// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/special_grid.h"

#include "core/texts.h"

#include <QStringList>

#include <algorithm>
#include <cmath>
#include <map>
#include <set>

// --- Version ------------------------------------------------------------
// special_grid.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr QChar EmptyCell = u'.';
constexpr QChar SmallTile = u'#';
constexpr QChar RowBreak = u'/';
constexpr QStringView PictureLetters = u"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";

using Cell = std::pair<int, int>;  // row, column: a map of these stands in reading order

// The cells of the same mark that touch this one side by side, and those that touch them
std::set<Cell> region(const std::map<Cell, QChar> &cells, const Cell &from)
{
    const QChar mark = cells.at(from);
    std::set<Cell> found{from};
    std::vector<Cell> todo{from};
    while (!todo.empty()) {
        const auto [row, column] = todo.back();
        todo.pop_back();
        for (const Cell &next : {Cell{row, column + 1}, Cell{row, column - 1}, Cell{row + 1, column}, Cell{row - 1, column}}) {
            const auto cell = cells.find(next);
            if (cell != cells.end() && cell->second == mark && found.insert(next).second)
                todo.push_back(next);
        }
    }
    return found;
}

}  // namespace

const char *layoutHelp()
{
    return QT_TRANSLATE_NOOP("ChronoThumbnails", "One line per row of cells: # is a small tile, . an empty cell, and a letter or digit filling a rectangle of cells is one larger tile (AA over AA is a tile of 2 x 2 cells). / also ends a row; spaces are left out. The frames fill the tiles in the order of the Order setting (Moments)");
}

void checkLayout(const SpecialLayout &layout)
{
    if (layout.columns < 1 || layout.rows < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the layout's grid has no cells")));
    if (layout.tiles.empty())
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the layout has no tiles")));
    std::map<Cell, int> taken;
    int number = 0;
    for (const Tile &tile : layout.tiles) {
        ++number;
        const QString name = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "tile {number} (column {column}, row {row}, {width} x {height} cells)"),
                                        {{"number", QString::number(number)}, {"column", QString::number(tile.column + 1)},
                                         {"row", QString::number(tile.row + 1)}, {"width", QString::number(tile.width)},
                                         {"height", QString::number(tile.height)}});
        if (tile.width < 1 || tile.height < 1)
            throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} has no cells"), {{"name", name}}));
        if (tile.column < 0 || tile.row < 0 || tile.column + tile.width > layout.columns || tile.row + tile.height > layout.rows)
            throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} lies outside the grid of {columns} x {rows} cells"),
                                       {{"name", name}, {"columns", QString::number(layout.columns)}, {"rows", QString::number(layout.rows)}}));
        for (int row = tile.row; row < tile.row + tile.height; ++row) {
            for (int column = tile.column; column < tile.column + tile.width; ++column) {
                const int other = taken.try_emplace({row, column}, number).first->second;
                if (other != number)
                    throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} overlaps tile {other}"),
                                               {{"name", name}, {"other", QString::number(other)}}));
            }
        }
    }
}

SpecialLayout parseLayout(const QString &text)
{
    QString picture = text;
    picture.replace(u"\r\n"_s, u"\n"_s).replace(u'\r', u'\n').replace(RowBreak, u'\n').remove(u' ').remove(u'\t');
    const QStringList lines = picture.split(u'\n');
    std::map<Cell, QChar> cells;
    for (int row = 0; row < lines.size(); ++row) {
        for (int column = 0; column < lines[row].size(); ++column) {
            if (lines[row][column] != EmptyCell)
                cells[{row, column}] = lines[row][column];
        }
    }
    if (cells.empty())
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the layout has no tiles: use {SMALL_TILE} for a small tile and letters for a larger one"),
                                   {{"SMALL_TILE", QString(SmallTile)}}));
    int firstColumn = cells.begin()->first.second;
    int lastColumn = firstColumn;
    for (const auto &[cell, mark] : cells) {
        firstColumn = std::min(firstColumn, cell.second);
        lastColumn = std::max(lastColumn, cell.second);
    }
    const int firstRow = cells.begin()->first.first;
    const int lastRow = cells.rbegin()->first.first;
    SpecialLayout layout{lastColumn - firstColumn + 1, lastRow - firstRow + 1, {}};
    std::set<Cell> seen;
    for (const auto &[cell, mark] : cells) {
        const auto [row, column] = cell;
        if (seen.contains(cell))
            continue;
        if (mark == SmallTile) {
            layout.tiles.push_back({column - firstColumn, row - firstRow, 1, 1});
            continue;
        }
        const std::set<Cell> part = region(cells, cell);
        seen.insert(part.begin(), part.end());
        int left = column;
        int right = column;
        for (const Cell &other : part) {
            left = std::min(left, other.second);
            right = std::max(right, other.second);
        }
        const int width = right - column + 1;
        const int height = part.rbegin()->first - row + 1;
        if (left != column || part.size() != size_t(width) * size_t(height))
            throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the cells of \"{mark}\" from column {column}, row {row} do not fill a rectangle"),
                                       {{"mark", QString(mark)}, {"column", QString::number(column + 1)}, {"row", QString::number(row + 1)}}));
        layout.tiles.push_back({column - firstColumn, row - firstRow, width, height});
    }
    return layout;
}

QString layoutPicture(const SpecialLayout &layout)
{
    QStringList rows(layout.rows, QString(layout.columns, EmptyCell));
    qsizetype larger = 0;
    for (const Tile &tile : layout.tiles) {
        const QChar mark = tile.width == 1 && tile.height == 1 ? SmallTile : PictureLetters[larger++ % PictureLetters.size()];
        for (int row = tile.row; row < tile.row + tile.height; ++row) {
            for (int column = tile.column; column < tile.column + tile.width; ++column)
                rows[row][column] = mark;
        }
    }
    return rows.join(u'\n');
}

Grid specialGrid(qint64 videoWidth, qint64 videoHeight, const SpecialLayout &layout, const SheetRules &sheet)
{
    if (videoWidth < 1 || videoHeight < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the size of the video is unknown")));
    checkSheetRules(sheet);
    checkLayout(layout);
    const auto [roomWidth, roomHeight] = largestSpace(sheet);
    const double aspect = double(videoWidth) / double(videoHeight);
    const double byColumns = double(roomWidth - (layout.columns - 1) * sheet.gapWidth) / layout.columns;
    const double byRows = double(roomHeight - (layout.rows - 1) * sheet.gapHeight) / layout.rows;
    const double width = std::floor(std::min(byColumns, byRows * aspect));
    const double height = width >= 1 ? std::floor(width / aspect) : 0;
    if (width < 1 || height < 1)
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "a layout of {columns} x {rows} cells does not fit on a sheet of the largest size"),
                                   {{"columns", QString::number(layout.columns)}, {"rows", QString::number(layout.rows)}}));
    return {layout.columns, layout.rows, qint64(width), qint64(height)};
}

std::vector<Place> tilePlaces(const Grid &grid, const SpecialLayout *layout, qint64 gapWidth, qint64 gapHeight)
{
    const qint64 stepX = grid.thumbnailWidth + gapWidth;
    const qint64 stepY = grid.thumbnailHeight + gapHeight;
    std::vector<Place> places;
    if (!layout) {
        places.reserve(size_t(grid.frames()));
        for (qint64 row = 0; row < grid.rows; ++row) {
            for (qint64 column = 0; column < grid.columns; ++column)
                places.push_back({column * stepX, row * stepY, grid.thumbnailWidth, grid.thumbnailHeight});
        }
        return places;
    }
    std::vector<Tile> tiles = layout->tiles;
    std::ranges::stable_sort(tiles, {}, [](const Tile &tile) { return std::pair(tile.row, tile.column); });
    for (const Tile &tile : tiles)
        places.push_back({tile.column * stepX, tile.row * stepY, tile.width * stepX - gapWidth, tile.height * stepY - gapHeight});
    return places;
}

}  // namespace thumbnails
