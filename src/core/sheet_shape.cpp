// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/sheet_shape.h"

#include <algorithm>

// --- Version ------------------------------------------------------------
// sheet_shape.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

double cutSize(double height)
{
    return std::max(0.0, height) * 0.2;
}

QPolygonF tileCorners(double left, double top, double width, double height, std::optional<Corners> corners)
{
    const double right = left + width;
    const double bottom = top + height;
    const bool cuts = corners && width > 0 && height > 0;
    const auto either = [&](Corners one, Corners both) { return cuts && (*corners == one || *corners == both); };
    const double cut = std::min({cutSize(height), width / 2, height / 2});
    QPolygonF points;
    const auto corner = [&points](bool cutOff, QPointF plain, QPointF first, QPointF second) {
        if (cutOff)
            points << first << second;
        else
            points << plain;
    };
    const bool topLeft = either(Corners::TopLeft, Corners::TopLeftBottomRight);
    points << QPointF(topLeft ? left + cut : left, top);
    corner(either(Corners::TopRight, Corners::TopRightBottomLeft), {right, top}, {right - cut, top}, {right, top + cut});
    corner(either(Corners::BottomRight, Corners::TopLeftBottomRight), {right, bottom}, {right, bottom - cut}, {right - cut, bottom});
    corner(either(Corners::BottomLeft, Corners::TopRightBottomLeft), {left, bottom}, {left + cut, bottom}, {left, bottom - cut});
    if (topLeft)
        points << QPointF(left, top + cut);
    return points;
}

}  // namespace thumbnails
