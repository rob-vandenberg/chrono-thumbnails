// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/positions.h"
#include "core/special_grid.h"

#include <optional>
#include <vector>

// --- Version ------------------------------------------------------------
// timeline.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The moments of the frames, and the order in which they fill the sheet (D-024).
namespace thumbnails {

enum class Flow { RowByRow, ColumnByColumn, Shuffle };

enum class Density {
    Oftener,  // the step divided by the factor
    Rarely,   // the step times the factor
    Each,     // one frame every so many seconds
};

// The intro or the outro: a part at the start or the end of the video with a density of its own
struct Part {
    Cut length;
    Density density = Density::Rarely;
    double oftener = 1;
    double rarely = 1;
    double eachSeconds = 1;
};

struct TimelineRules {
    Cut cutStart;
    Cut cutEnd;
    bool firstAtStart = false;
    bool lastAtEnd = false;
    std::optional<double> stepSeconds;       // a frame every so many seconds instead of an even spread
    std::optional<double> randomizePercent;  // each step is stretched or shortened by chance, up to half this share
    std::optional<Part> intro;
    std::optional<Part> outro;
    bool specialMatrix = false;  // Mosaic: Oftener and Each then ask for a grid that grows as well
    bool extend = false;         // the grid grows until every step has a place
};

// The most steps that are counted, so a tiny step can never run on forever
inline constexpr qint64 MostSteps = 100'000;

double baseStep(double spanSeconds, qint64 count, const TimelineRules &rules);
// The places a fixed time step needs, at least one
qint64 placesNeeded(double durationSeconds, double frameSeconds, const TimelineRules &rules);
// The positions for at most `count` places in time order, or every step that fits when there is no count
std::vector<double> timelinePositions(double durationSeconds, double frameSeconds, std::optional<qint64> count, const TimelineRules &rules);
// The numbers of the places in the order the frames fill them; Shuffle draws it from the seed, the same in every run
std::vector<int> placeOrder(const std::vector<Place> &places, Flow flow, const QString &seed);
// The position tried instead of a frame of one colour; none for a frame without a neighbour
std::optional<double> substitutePosition(const std::vector<double> &positions, size_t index);

}  // namespace thumbnails
