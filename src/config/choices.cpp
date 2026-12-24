// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/choices.h"

// --- Version ------------------------------------------------------------
// choices.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

bool extends(const FieldValues &profile)
{
    return profile.text("overflow"_L1) != "leave_out"_L1;
}

bool severalSheets(const FieldValues &profile)
{
    return profile.text("overflow"_L1).startsWith("several"_L1);
}

bool mainSheetToo(const FieldValues &profile)
{
    return profile.text("overflow"_L1) == "several_and_all"_L1;
}

bool barsInBackground(const FieldValues &profile)
{
    return profile.text("bars_in"_L1) == "background"_L1;
}

bool skipExisting(const FieldValues &program)
{
    return program.text("existing_sheets"_L1) == "skip"_L1;
}

bool alwaysNumbered(const FieldValues &program)
{
    return program.text("name_taken"_L1) == "number_always"_L1 && !skipExisting(program);
}

bool preventCollisions(const FieldValues &program)
{
    return program.text("name_taken"_L1) == "number_other"_L1;
}

QJsonObject profileChoices(const QJsonObject &stored, bool oldSeveralFiles)
{
    QJsonObject found;
    if (!stored.contains("tile_height"_L1)) {
        // In the old order: the first one that is on counts
        found["tile_height"_L1] = stored["simple_as_original"_L1].toBool() ? u"original"_s
            : stored["simple_fit_screen"_L1].toBool()                      ? u"fit_sheet"_s
            : stored["simple_force_16_9"_L1].toBool()                      ? u"force_16_9"_s
            : stored["simple_auto_height"_L1].toBool(true)                 ? u"video_shape"_s
                                                                           : u"fixed"_s;
    }
    if (!stored.contains("bars_in"_L1))
        found["bars_in"_L1] = stored["background_for_16_9"_L1].toBool() ? u"background"_s : u"black"_s;
    if (!stored.contains("overflow"_L1)) {
        found["overflow"_L1] = !stored["specific_step_extend"_L1].toBool() ? u"leave_out"_s
            : !oldSeveralFiles                                             ? u"grow"_s
            : stored["main_screenlist"_L1].toBool()                        ? u"several_and_all"_s
                                                                           : u"several"_s;
    }
    return found;
}

QJsonObject programChoices(const QJsonObject &stored)
{
    QJsonObject found;
    const bool skip = stored["skip_existing"_L1].toBool();
    if (!stored.contains("existing_sheets"_L1))
        found["existing_sheets"_L1] = skip ? u"skip"_s : u"make_again"_s;
    if (!stored.contains("name_taken"_L1)) {
        const bool numbers = stored["numbered_names"_L1].toBool();
        const bool prevent = stored["prevent_collisions"_L1].toBool();
        // With skipping on, the numbers did nothing, so that choice is kept for when skipping goes off
        found["name_taken"_L1] = numbers && !(skip && prevent) ? u"number_always"_s : prevent ? u"number_other"_s : u"overwrite"_s;
    }
    return found;
}

}  // namespace thumbnails
