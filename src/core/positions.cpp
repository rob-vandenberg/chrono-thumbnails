// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/positions.h"

#include "core/texts.h"

#include <algorithm>
#include <cmath>

// --- Version ------------------------------------------------------------
// positions.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

double Cut::secondsOf(double durationSeconds) const
{
    return unit == CutUnit::Seconds ? amount : durationSeconds * amount / 100;
}

double lastPossiblePosition(double durationSeconds, double frameSeconds)
{
    return std::max(0.0, durationSeconds - frameSeconds);
}

void checkPart(const Cut &part, const QString &secondsName, const QString &percentName)
{
    if (part.unit == CutUnit::Percent) {
        if (!std::isfinite(part.amount) || part.amount < 0 || part.amount > 100)
            throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} must be from 0 to 100, not {amount}"),
                                        {{"name", percentName}, {"amount", shownNumber(part.amount)}}));
    } else if (!std::isfinite(part.amount) || part.amount < 0) {
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} must be 0 or more, not {amount}"),
                                    {{"name", secondsName}, {"amount", shownNumber(part.amount)}}));
    }
}

std::pair<double, double> frameSpan(double durationSeconds, double frameSeconds, const Cut &start, const Cut &end)
{
    if (!std::isfinite(durationSeconds) || !std::isfinite(frameSeconds) || durationSeconds <= 0 || frameSeconds <= 0)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the length of the video and of one frame must be above zero")));
    checkPart(start, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Skip the first, seconds")), translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Skip the first, %")));
    checkPart(end, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Skip the last, seconds")), translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Skip the last, %")));
    const double lastPossible = lastPossiblePosition(durationSeconds, frameSeconds);
    const double first = start.secondsOf(durationSeconds);
    const double last = std::min(durationSeconds - end.secondsOf(durationSeconds), lastPossible);
    if (last <= first)
        return {0.0, lastPossible};
    return {first, last};
}

std::vector<double> evenPositions(double first, double last, int count)
{
    if (count == 1)
        return {(first + last) / 2};
    const double step = (last - first) / (count - 1);
    std::vector<double> positions;
    positions.reserve(static_cast<size_t>(count));
    for (int index = 0; index < count - 1; ++index)
        positions.push_back(first + index * step);
    positions.push_back(last);
    return positions;
}

std::vector<double> framePositions(double durationSeconds, double frameSeconds, int count, const Cut &start, const Cut &end)
{
    if (count < 1)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the number of frames must be at least 1, not {count}"),
                                    {{"count", QString::number(count)}}));
    const auto [first, last] = frameSpan(durationSeconds, frameSeconds, start, end);
    return evenPositions(first, last, count);
}

}  // namespace thumbnails
