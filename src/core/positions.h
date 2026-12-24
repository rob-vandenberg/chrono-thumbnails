// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QString>

#include <utility>
#include <vector>

// --- Version ------------------------------------------------------------
// positions.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Where in a video its frames are taken (D-003).
namespace thumbnails {

enum class CutUnit { Seconds, Percent };

// A part at the start or the end of a video where no frame is taken
struct Cut {
    double amount = 0;
    CutUnit unit = CutUnit::Seconds;

    double secondsOf(double durationSeconds) const;
};

// The first and the last position the cuts leave, in seconds; the whole video when they leave nothing. The last possible
// position is the start of the last frame: a frame asked for at the very end of a video does not exist.
std::pair<double, double> frameSpan(double durationSeconds, double frameSeconds, const Cut &start = {}, const Cut &end = {});
// Refuses a part below 0 seconds or outside 0 to 100 percent; the message names the field as the screen does
void checkPart(const Cut &part, const QString &secondsName, const QString &percentName);
double lastPossiblePosition(double durationSeconds, double frameSeconds);
// Positions from first to last, the same time apart; one frame is taken in the middle
std::vector<double> evenPositions(double first, double last, int count);
std::vector<double> framePositions(double durationSeconds, double frameSeconds, int count, const Cut &start = {}, const Cut &end = {});

}  // namespace thumbnails
