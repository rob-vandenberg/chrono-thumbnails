// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QPoint>
#include <QSize>
#include <QString>

#include <optional>
#include <vector>

// --- Version ------------------------------------------------------------
// combine.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The sheets of a run in one picture (D-027): how many go in one, and where each of them goes.
namespace thumbnails {

struct Packing {
    qint64 width = 0;
    qint64 height = 0;
    std::vector<std::pair<qint64, qint64>> places;  // the top left corner of each sheet, in their order
    bool operator==(const Packing &) const = default;
};

// The word for all sheets as it is stored, and as it is shown (not translated yet); both are accepted
inline constexpr char AllSheets[] = "All";
// The sheets per picture: nothing for All, else a whole number; throws ValueError for another text
std::optional<qint64> packSize(const QString &text);
// How many sheets every picture holds, the last one the rest
std::vector<qint64> packs(qint64 sheets, std::optional<qint64> size);
// One under the other, or side by side
Packing pack(const std::vector<QSize> &sizes, bool horizontally);

}  // namespace thumbnails
