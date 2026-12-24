// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/block_values.h"

#include "config/choices.h"

#include <cmath>

// --- Version ------------------------------------------------------------
// block_values.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

// The block holds the place of a choice in its own list, not the choice itself

qint64 unitPlace(const QString &unit)
{
    return unit == "seconds"_L1 ? 1 : 0;
}

qint64 cornerPlace(const QString &corner)
{
    static const QStringList order{u"top_left"_s, u"top_right"_s, u"bottom_right"_s, u"bottom_left"_s};
    return order.indexOf(corner);
}

qint64 densityPlace(const QString &density)
{
    static const QStringList order{u"oftener"_s, u"rarely"_s, u"each"_s};
    return order.indexOf(density);
}

qint64 timeoutPlace(const QString &timeout)
{
    const auto found = std::ranges::find_if(timeouts(), [&](const Choice &choice) { return timeout == QLatin1StringView(choice.value); });
    return found - timeouts().begin();
}

qint64 rounded(double number)
{
    return qint64(std::nearbyint(number));
}

}  // namespace

BlockValues profileBlockValues(const Profile &profile)
{
    const bool simple = profile.text("grid_mode"_L1) == "simple"_L1;
    const QString height = profile.text("tile_height"_L1);
    BlockValues values;
    values[u"xTiles"_s] = simple ? qint64(profile.whole("simple_columns"_L1)) : qint64(0);
    values[u"yTiles"_s] = simple ? qint64(profile.whole("simple_rows"_L1)) : qint64(0);
    values[u"tileWidth"_s] = simple ? qint64(profile.whole("simple_tile_width"_L1)) : qint64(0);
    values[u"tileHeight"_s] = simple ? qint64(profile.whole("simple_tile_height"_L1)) : qint64(0);
    values[u"autoHeight"_s] = height == "video_shape"_L1;
    values[u"fitScreen"_s] = height == "fit_sheet"_L1;
    values[u"asOriginal"_s] = height == "original"_L1;
    values[u"force169"_s] = height == "force_16_9"_L1;
    values[u"gapWidth"_s] = qint64(profile.whole("gap_width"_L1));
    values[u"gapHeight"_s] = qint64(profile.whole("gap_height"_L1));
    values[u"specificTime"_s] = profile.flag("specific_step_on"_L1);
    values[u"specificTimestep"_s] = profile.number("specific_step_seconds"_L1);
    values[u"randomize"_s] = profile.flag("randomize_on"_L1);
    values[u"randomizePercent"_s] = rounded(profile.number("randomize_percent"_L1));
    values[u"cutFirst"_s] = profile.flag("cut_start_on"_L1);
    values[u"cutFirstChoice"_s] = unitPlace(profile.text("cut_start_unit"_L1));
    values[u"cutFirstPercents"_s] = rounded(profile.number("cut_start_percent"_L1));
    values[u"cutFirstSeconds"_s] = profile.number("cut_start_seconds"_L1);
    values[u"cutLast"_s] = profile.flag("cut_end_on"_L1);
    values[u"cutLastChoice"_s] = unitPlace(profile.text("cut_end_unit"_L1));
    values[u"cutLastPercents"_s] = rounded(profile.number("cut_end_percent"_L1));
    values[u"cutLastSeconds"_s] = profile.number("cut_end_seconds"_L1);
    values[u"captureFirst"_s] = profile.flag("first_frame_at_start"_L1);
    values[u"captureLast"_s] = profile.flag("last_frame_at_end"_L1);
    values[u"considerFirst"_s] = profile.flag("intro_on"_L1);
    values[u"considerFirstChoice"_s] = unitPlace(profile.text("intro_unit"_L1));
    values[u"considerFirstPercents"_s] = rounded(profile.number("intro_percent"_L1));
    values[u"considerFirstSeconds"_s] = profile.number("intro_seconds"_L1);
    values[u"considerLast"_s] = profile.flag("outro_on"_L1);
    values[u"considerLastChoice"_s] = unitPlace(profile.text("outro_unit"_L1));
    values[u"considerLastPercents"_s] = rounded(profile.number("outro_percent"_L1));
    values[u"considerLastSeconds"_s] = profile.number("outro_seconds"_L1);
    values[u"takeShotsFirstChoice"_s] = densityPlace(profile.text("intro_density"_L1));
    values[u"takeShotsFirstTimesOftener"_s] = profile.number("intro_oftener"_L1);
    values[u"takeShotsFirstTimesRarely"_s] = profile.number("intro_rarely"_L1);
    values[u"takeShotsFirstSeconds"_s] = profile.number("intro_every_seconds"_L1);
    values[u"takeShotsLastChoice"_s] = densityPlace(profile.text("outro_density"_L1));
    values[u"takeShotsLastTimesOftener"_s] = profile.number("outro_oftener"_L1);
    values[u"takeShotsLastTimesRarely"_s] = profile.number("outro_rarely"_L1);
    values[u"takeShotsLastSeconds"_s] = profile.number("outro_every_seconds"_L1);
    values[u"substituteBlackFrames"_s] = profile.flag("replace_single_colour_frames"_L1);
    values[u"extendMatrixForSpecificTime"_s] = extends(profile);
    values[u"createTheMainPicture"_s] = mainSheetToo(profile);
    values[u"simpleMatrixOrTemplate"_s] = profile.text("grid_mode"_L1) != "special"_L1;
    values[u"templateNumber"_s] = qint64(profile.whole("special_preset"_L1));
    values[u"whiteBorders"_s] = profile.flag("white_border_on"_L1);
    values[u"whiteBordersSize"_s] = qint64(profile.whole("white_border_px"_L1));
    values[u"timelineDirection"_s] = qint64(profile.text("timeline_flow"_L1) == "row_by_row"_L1 ? 1 : 0);
    values[u"bgColor"_s] = blockColour(profile.text("background_colour"_L1));
    values[u"customBG"_s] = profile.flag("background_image_on"_L1);
    values[u"customBGPath"_s] = profile.text("background_image"_L1);
    values[u"useItFor169"_s] = barsInBackground(profile);
    values[u"timeStamp"_s] = profile.flag("time_on"_L1);
    values[u"timeFont"_s] = blockFont(profile.text("time_font"_L1), profile.number("time_font_size"_L1), profile.flag("time_bold"_L1));
    values[u"timeColor"_s] = blockColour(profile.text("time_colour"_L1));
    values[u"timeContour"_s] = profile.flag("time_contour_on"_L1);
    values[u"timeContourColor"_s] = blockColour(profile.text("time_contour_colour"_L1));
    values[u"timeOpacity"_s] = qint64(profile.whole("time_opacity"_L1));
    values[u"timePosition"_s] = cornerPlace(profile.text("time_corner"_L1));
    values[u"grayScale"_s] = profile.flag("greyscale"_L1);
    values[u"dropShadow"_s] = profile.flag("shadow_on"_L1);
    values[u"shadowColor"_s] = blockColour(profile.text("shadow_colour"_L1));
    values[u"shadowContour"_s] = profile.flag("shadow_contour"_L1);
    values[u"shadowContourColor"_s] = blockColour(profile.text("shadow_colour"_L1));
    values[u"shadowOpacity"_s] = qint64(profile.whole("shadow_opacity"_L1));
    values[u"shadowOffset"_s] = qint64(profile.whole("shadow_offset"_L1));
    values[u"waterMark"_s] = profile.flag("watermark_on"_L1);
    values[u"waterMarkPath"_s] = profile.text("watermark_image"_L1);
    values[u"waterMarkColor"_s] = blockColour(profile.text("watermark_transparent_colour"_L1));
    values[u"waterMarkOpacity"_s] = qint64(profile.whole("watermark_opacity"_L1));
    values[u"detailsFont"_s] = blockFont(profile.text("header_font"_L1), profile.number("header_font_size"_L1), profile.flag("header_bold"_L1));
    values[u"detailsColor"_s] = blockColour(profile.text("header_colour"_L1));
    values[u"cutEdges"_s] = profile.flag("cut_corners"_L1);
    values[u"strokeInside"_s] = profile.flag("outline_on"_L1);
    values[u"strokeInsideColor"_s] = blockColour(profile.text("outline_colour"_L1));
    values[u"strokeOutside"_s] = profile.flag("outside_border_on"_L1);
    values[u"strokeOutsideColor"_s] = blockColour(profile.text("outside_border_colour"_L1));
    values[u"multiFiles"_s] = severalSheets(profile);
    return values;
}

BlockValues programBlockValues(const FieldValues &program)
{
    BlockValues values;
    values[u"separateTiles"_s] = program.flag("frame_files_on"_L1);
    values[u"applyEffects"_s] = program.flag("frame_files_effects"_L1);
    values[u"applyWatermark"_s] = program.flag("frame_files_watermark"_L1);
    values[u"keepOriginalSize"_s] = program.flag("frame_files_original_size"_L1);
    values[u"combineInOne"_s] = program.flag("combine_on"_L1);
    values[u"horizontally"_s] = program.flag("combine_horizontally"_L1);
    values[u"outputToYourFolder"_s] = program.flag("own_folder_on"_L1);
    values[u"outputPath"_s] = program.text("own_folder"_L1);
    values[u"preserveFS"_s] = program.flag("preserve_folders"_L1);
    values[u"addTime"_s] = program.flag("frame_files_time_in_name"_L1);
    values[u"classicOutput"_s] = true;
    values[u"vtxExt"_s] = true;
    values[u"removeVideoExt"_s] = program.flag("remove_video_extension"_L1);
    values[u"jpegQuality"_s] = qint64(program.whole("jpeg_quality"_L1));
    values[u"skipExisting"_s] = skipExisting(program);
    values[u"itsOwnFolder"_s] = program.flag("folder_per_job"_L1);
    values[u"incrementalFilenames"_s] = program.text("name_taken"_L1) == "number_always"_L1;
    values[u"addSuffix"_s] = program.flag("custom_suffix_on"_L1);
    values[u"suffix"_s] = program.text("custom_suffix"_L1);
    values[u"timeLimit"_s] = timeoutPlace(program.text("sheet_timeout"_L1));
    values[u"theSameDateTime"_s] = program.flag("keep_original_date"_L1);
    values[u"deleteBrokenVTXInTheOutputFolder"_s] = program.flag("delete_orphans"_L1);
    values[u"preventCollisions"_s] = qint64(preventCollisions(program) ? 1 : 0);
    return values;
}

}  // namespace thumbnails
