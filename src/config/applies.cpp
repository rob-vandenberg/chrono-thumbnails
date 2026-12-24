// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/applies.h"

#include <QCoreApplication>
#include <QHash>

#include <algorithm>

// --- Version ------------------------------------------------------------
// applies.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

using Applies = std::function<bool(const CurrentValue &)>;
using Keys = std::vector<const char *>;

struct Rule {
    Applies applies;
    const char *reason;
};

bool isOn(const CurrentValue &current, const char *key)
{
    return current(key) == FieldValue(true);
}

bool holds(const CurrentValue &current, const char *key, const char *value)
{
    return current(key) == FieldValue(QString::fromLatin1(value));
}

Applies on(const char *key)
{
    return [key](const CurrentValue &current) { return isOn(current, key); };
}

Applies off(const char *key)
{
    return [key](const CurrentValue &current) { return !isOn(current, key); };
}

Applies all(const Keys &keys)
{
    return [keys](const CurrentValue &current) { return std::ranges::all_of(keys, [&](const char *key) { return isOn(current, key); }); };
}

Applies any(const Keys &keys)
{
    return [keys](const CurrentValue &current) { return std::ranges::any_of(keys, [&](const char *key) { return isOn(current, key); }); };
}

Applies is(const char *key, const char *value)
{
    return [key, value](const CurrentValue &current) { return holds(current, key, value); };
}

Applies isNot(const char *key, const char *value)
{
    return [key, value](const CurrentValue &current) { return !holds(current, key, value); };
}

const QHash<QString, Rule> &rules()
{
    static const QHash<QString, Rule> table = {
        {u"simple_tile_width"_s, {isNot("tile_height", "original"), QT_TRANSLATE_NOOP("ChronoThumbnails", "The video's own size sets the width too")}},
        {u"simple_tile_height"_s, {is("tile_height", "fixed"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with a fixed tile height")}},
        {u"bars_in"_s, {is("tile_height", "force_16_9"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with a tile height of 16:9")}},
        {u"simple_fit_screen_shape"_s, {is("tile_height", "video_shape"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with a tile height from the video's shape")}},
        {u"special_preset"_s, {is("special_use", "preset"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only when Use is Preset")}},
        {u"special_layout"_s, {is("special_use", "construction_set"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only when Use is Construction Set")}},
        {u"special_slot_1"_s, {is("special_use", "slot_1"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only when Use is Slot 1")}},
        {u"special_slot_2"_s, {is("special_use", "slot_2"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only when Use is Slot 2")}},
        {u"special_slot_3"_s, {is("special_use", "slot_3"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only when Use is Slot 3")}},
        {u"specific_step_seconds"_s, {on("specific_step_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with one frame every so many seconds")}},
        {u"overflow"_s, {on("specific_step_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with one frame every so many seconds")}},
        {u"last_frame_at_end"_s, {off("specific_step_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Does nothing with one frame every so many seconds: the steps decide where the last frame falls")}},
        {u"cut_start_percent"_s, {on("cut_start_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Skip the first on")}},
        {u"cut_start_seconds"_s, {on("cut_start_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Skip the first on")}},
        {u"cut_start_unit"_s, {on("cut_start_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Skip the first on")}},
        {u"cut_end_percent"_s, {on("cut_end_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Skip the last on")}},
        {u"cut_end_seconds"_s, {on("cut_end_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Skip the last on")}},
        {u"cut_end_unit"_s, {on("cut_end_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Skip the last on")}},
        {u"randomize_percent"_s, {on("randomize_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Move each frame by chance on")}},
        {u"intro_percent"_s, {on("intro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the first on")}},
        {u"intro_seconds"_s, {on("intro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the first on")}},
        {u"intro_unit"_s, {on("intro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the first on")}},
        {u"intro_density"_s, {on("intro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the first on")}},
        {u"intro_oftener"_s, {on("intro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the first on")}},
        {u"intro_rarely"_s, {on("intro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the first on")}},
        {u"intro_every_seconds"_s, {on("intro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the first on")}},
        {u"outro_percent"_s, {on("outro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the last on")}},
        {u"outro_seconds"_s, {on("outro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the last on")}},
        {u"outro_unit"_s, {on("outro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the last on")}},
        {u"outro_density"_s, {on("outro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the last on")}},
        {u"outro_oftener"_s, {on("outro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the last on")}},
        {u"outro_rarely"_s, {on("outro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the last on")}},
        {u"outro_every_seconds"_s, {on("outro_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Count the last on")}},
        {u"white_border_px"_s, {on("white_border_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with White border on")}},
        {u"outline_colour"_s, {on("outline_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Outline on")}},
        {u"outline_px"_s, {on("outline_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Outline on")}},
        {u"shadow_colour"_s, {on("shadow_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Drop shadow on")}},
        {u"shadow_contour"_s, {on("shadow_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Drop shadow on")}},
        {u"shadow_opacity"_s, {on("shadow_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Drop shadow on")}},
        {u"shadow_offset"_s, {on("shadow_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Drop shadow on")}},
        {u"cut_corners_template"_s, {on("cut_corners"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Cut corners on")}},
        {u"time_font"_s, {on("time_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Show the time on")}},
        {u"time_colour"_s, {on("time_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Show the time on")}},
        {u"time_corner"_s, {on("time_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Show the time on")}},
        {u"time_contour_on"_s, {on("time_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Show the time on")}},
        {u"time_opacity"_s, {on("time_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Show the time on")}},
        {u"time_max_width_percent"_s, {on("time_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Show the time on")}},
        {u"time_contour_colour"_s, {all({"time_on", "time_contour_on"}), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Show the time and Contour on")}},
        {u"time_contour"_s, {all({"time_on", "time_contour_on"}), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Show the time and Contour on")}},
        {u"background_image"_s, {on("background_image_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Your background on")}},
        {u"watermark_image"_s, {on("watermark_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Watermark on")}},
        {u"watermark_transparent_colour"_s, {on("watermark_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Watermark on")}},
        {u"watermark_opacity"_s, {on("watermark_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Watermark on")}},
        {u"watermark_position"_s, {on("watermark_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Watermark on")}},
        {u"zoom_small_pictures"_s, {any({"background_image_on", "watermark_on"}), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Your background or Watermark on")}},
        {u"outside_border_colour"_s, {on("outside_border_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with A line around the whole sheet on")}},
        {u"own_folder"_s, {on("own_folder_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only when the sheets are saved in this folder")}},
        {u"preserve_folders"_s, {on("own_folder_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only when the sheets are saved in this folder")}},
        {u"delete_orphans"_s, {on("own_folder_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only when the sheets are saved in this folder")}},
        {u"custom_suffix"_s, {on("custom_suffix_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Add a suffix on")}},
        {u"jpeg_quality"_s, {is("output_format", "jpg"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with the file type JPG")}},
        {u"frame_files_effects"_s, {on("frame_files_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Also save each frame as a picture on")}},
        {u"frame_files_watermark"_s, {on("frame_files_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Also save each frame as a picture on")}},
        {u"frame_files_original_size"_s, {on("frame_files_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Also save each frame as a picture on")}},
        {u"frame_files_time_in_name"_s, {on("frame_files_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Also save each frame as a picture on")}},
        {u"combine_horizontally"_s, {on("combine_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Also put all sheets of a run in one picture on")}},
        {u"combine_pack"_s, {on("combine_on"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with Also put all sheets of a run in one picture on")}},
    };
    return table;
}

}  // namespace

std::optional<const char *> idleReason(const QString &key, const CurrentValue &current)
{
    const auto rule = rules().constFind(key);
    if (rule == rules().constEnd() || rule->applies(current))
        return {};
    return rule->reason;
}

std::optional<const char *> idleOptionReason(const QString &key, const QString &answer, const CurrentValue &current)
{
    // Denser and every count only with a step of their own, and for a Mosaic only when it may grow (D-024)
    if ((key == "intro_density"_L1 || key == "outro_density"_L1) && (answer == "oftener"_L1 || answer == "each"_L1)) {
        if (isOn(current, "specific_step_on") && (!holds(current, "grid_mode", "special") || !holds(current, "overflow", "leave_out")))
            return {};
        return QT_TRANSLATE_NOOP("ChronoThumbnails", "Only with one frame every so many seconds, and for a Mosaic only when the frames that do not fit make the grid larger or more sheets");
    }
    if (key == "name_taken"_L1 && answer == "number_always"_L1 && holds(current, "existing_sheets", "skip"))
        return QT_TRANSLATE_NOOP("ChronoThumbnails", "Does nothing while the videos whose sheets exist are skipped");
    return {};
}

}  // namespace thumbnails
