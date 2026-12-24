// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QPolygonF>

#include <optional>

// --- Version ------------------------------------------------------------
// sheet_shape.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The shape of a tile whose corners are cut off (D-025).
namespace thumbnails {

enum class Corners { TopLeft, TopRight, BottomRight, BottomLeft, TopLeftBottomRight, TopRightBottomLeft };

// How far a cut reaches from its corner, along both sides: a fifth of the tile's height
double cutSize(double height);
// The corner points, clockwise from the top left; a cut corner gives two points instead of one
QPolygonF tileCorners(double left, double top, double width, double height, std::optional<Corners> corners);

}  // namespace thumbnails
