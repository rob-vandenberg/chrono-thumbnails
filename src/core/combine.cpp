// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/combine.h"

#include "core/texts.h"

#include <algorithm>

// --- Version ------------------------------------------------------------
// combine.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

std::optional<qint64> packSize(const QString &text)
{
    const QString all = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "All"));
    const QString typed = text.trimmed();
    if (typed.compare(QLatin1StringView(AllSheets), Qt::CaseInsensitive) == 0 || typed.compare(all, Qt::CaseInsensitive) == 0)
        return {};
    constexpr qint64 Most = 1'000'000'000'000;  // more sheets than any run has: they all go in one picture
    qint64 number = 0;
    bool digits = !typed.isEmpty();
    for (const QChar character : typed) {
        digits = digits && character.isDigit();
        number = std::min(Most, number * 10 + std::max(0, character.digitValue()));
    }
    if (!digits || number < 1)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Sheets per picture must be {ALL} or a whole number of sheets of 1 or more, not \"{text}\""),
                                    {{"ALL", all}, {"text", text}}));
    return number;
}

std::vector<qint64> packs(qint64 sheets, std::optional<qint64> size)
{
    std::vector<qint64> counts;
    const qint64 step = size.value_or(sheets);
    for (qint64 left = sheets; left > 0; left -= step)
        counts.push_back(std::min(step, left));
    return counts;
}

Packing pack(const std::vector<QSize> &sizes, bool horizontally)
{
    Packing packing;
    for (const QSize &sheet : sizes) {
        packing.places.emplace_back(horizontally ? packing.width : 0, horizontally ? 0 : packing.height);
        if (horizontally) {
            packing.width += sheet.width();
            packing.height = std::max<qint64>(packing.height, sheet.height());
        } else {
            packing.height += sheet.height();
            packing.width = std::max<qint64>(packing.width, sheet.width());
        }
    }
    return packing;
}

}  // namespace thumbnails
