// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/auto_grid.h"

#include <QString>

#include <vector>

// --- Version ------------------------------------------------------------
// special_grid.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The Mosaic layout (D-023): large and small tiles on a grid of cells, from a preset or from a picture in text.
namespace thumbnails {

struct Tile {
    int column = 0;  // the cell of its top left corner, from 0
    int row = 0;
    int width = 1;  // in cells
    int height = 1;
    bool operator==(const Tile &) const = default;
};

struct SpecialLayout {
    int columns = 0;
    int rows = 0;
    std::vector<Tile> tiles;  // in reading order
    bool operator==(const SpecialLayout &) const = default;
};

// Where a picture goes, in pixels from the top left corner of the thumbnails
struct Place {
    qint64 left = 0;
    qint64 top = 0;
    qint64 width = 0;
    qint64 height = 0;
    bool operator==(const Place &) const = default;
};

// The presets, numbered from 1 in the program: preset 1 is the first
const std::vector<SpecialLayout> &presets();
// The help under the pointer of a set of the person's own, not translated yet
const char *layoutHelp();
void checkLayout(const SpecialLayout &layout);
// # is a small tile, . an empty cell, a letter filling a rectangle one larger tile; / also ends a row
SpecialLayout parseLayout(const QString &text);
QString layoutPicture(const SpecialLayout &layout);
Grid specialGrid(qint64 videoWidth, qint64 videoHeight, const SpecialLayout &layout, const SheetRules &sheet);
// The places in reading order; without a layout every cell of the grid is one
std::vector<Place> tilePlaces(const Grid &grid, const SpecialLayout *layout, qint64 gapWidth, qint64 gapHeight);

}  // namespace thumbnails
