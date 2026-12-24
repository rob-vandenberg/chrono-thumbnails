// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/sheet_rules.h"

#include "config/choices.h"

#include <algorithm>
#include <cmath>

// --- Version ------------------------------------------------------------
// sheet_rules.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

// The fields of one part of the video start with the same word; its key is a text of its own, which the field is read by
class PartFields {
public:
    PartFields(const Profile &profile, const char *prefix) : m_profile(profile), m_prefix(prefix) {}

    QByteArray key(const char *name) const { return m_prefix + '_' + name; }
    bool isOn() const { return m_profile.flag(QLatin1StringView(key("on"))); }
    double number(const char *name) const { return m_profile.number(QLatin1StringView(key(name))); }
    QString text(const char *name) const { return m_profile.text(QLatin1StringView(key(name))); }

    Cut cut() const
    {
        if (!isOn())
            return {};
        if (text("unit") == "percent"_L1)
            return {number("percent"), CutUnit::Percent};
        return {number("seconds"), CutUnit::Seconds};
    }

    std::optional<Part> part() const
    {
        if (!isOn())
            return {};
        const QString chosen = text("density");
        const Density density = chosen == "oftener"_L1 ? Density::Oftener : chosen == "rarely"_L1 ? Density::Rarely : Density::Each;
        return Part{cut(), density, number("oftener"), number("rarely"), number("every_seconds")};
    }

private:
    const Profile &m_profile;
    QByteArray m_prefix;
};

}  // namespace

TimelineRules timelineRules(const Profile &profile)
{
    TimelineRules rules;
    rules.cutStart = PartFields(profile, "cut_start").cut();
    rules.cutEnd = PartFields(profile, "cut_end").cut();
    rules.firstAtStart = profile.flag("first_frame_at_start"_L1);
    rules.lastAtEnd = profile.flag("last_frame_at_end"_L1);
    if (profile.flag("specific_step_on"_L1))
        rules.stepSeconds = profile.number("specific_step_seconds"_L1);
    if (profile.flag("randomize_on"_L1))
        rules.randomizePercent = profile.number("randomize_percent"_L1);
    rules.intro = PartFields(profile, "intro").part();
    rules.outro = PartFields(profile, "outro").part();
    rules.specialMatrix = profile.text("grid_mode"_L1) == "special"_L1;
    rules.extend = extends(profile);
    return rules;
}

SimpleGridRules simpleRules(const Profile &profile)
{
    const QString chosen = profile.text("tile_height"_L1);
    SimpleGridRules rules;
    rules.columns = profile.whole("simple_columns"_L1);
    rules.rows = profile.whole("simple_rows"_L1);
    rules.tileWidth = profile.whole("simple_tile_width"_L1);
    rules.tileHeight = profile.whole("simple_tile_height"_L1);
    rules.height = chosen == "original"_L1 ? TileHeight::AsOriginal
        : chosen == "fit_sheet"_L1         ? TileHeight::FitScreen
        : chosen == "force_16_9"_L1        ? TileHeight::Force16To9
        : chosen == "video_shape"_L1       ? TileHeight::Auto
                                           : TileHeight::Typed;
    rules.fitScreenShape = profile.flag("simple_fit_screen_shape"_L1);
    rules.swapForVertical = profile.flag("simple_swap_for_vertical"_L1);
    rules.stepped = profile.flag("specific_step_on"_L1);
    return rules;
}

SpecialLayout specialLayout(const Profile &profile)
{
    const QString use = profile.text("special_use"_L1);
    if (use == "preset"_L1) {
        const int number = profile.whole("special_preset"_L1);
        if (number < 1 || number > int(presets().size()))
            throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "there is no preset {number}: the presets are 1 to {len}"),
                                       {{"number", QString::number(number)}, {"len", QString::number(presets().size())}}));
        return presets()[size_t(number - 1)];
    }
    const QLatin1StringView key = use == "construction_set"_L1 ? "special_layout"_L1
        : use == "slot_1"_L1                                   ? "special_slot_1"_L1
        : use == "slot_2"_L1                                   ? "special_slot_2"_L1
                                                               : "special_slot_3"_L1;
    try {
        return parseLayout(profile.text(key));
    } catch (const GridError &error) {
        throw GridError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{field}: {error}"), {{"field", fieldOf(key)->name()}, {"error", error.message()}}));
    }
}

QString videoSeed(const Video &video, double durationSeconds)
{
    return video.shown() + u'|' + shownNumber(durationSeconds);
}

std::pair<int, int> fittedSize(int videoWidth, int videoHeight, int tileWidth, int tileHeight)
{
    const double scale = std::min(double(tileWidth) / videoWidth, double(tileHeight) / videoHeight);
    const auto fitted = [scale](int size, int room) { return std::max(1, std::min(room, int(std::nearbyint(size * scale)))); };
    return {fitted(videoWidth, tileWidth), fitted(videoHeight, tileHeight)};
}

}  // namespace thumbnails
