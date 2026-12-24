// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "drawing/sheet.h"

// --- Version ------------------------------------------------------------
// sheet_plan.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// What the sheets of one video will be, before any frame is taken (D-024, D-026).
namespace thumbnails {

struct PlannedSheet {
    int part = 0;  // 0 the main sheet, 1 and up a part of a video with several sheets
    SheetLayout layout;
    std::vector<double> positions;  // of its frames, in time order
    std::vector<int> order;         // the places in the order the frames fill them
};

struct SheetPlan {
    Video video;
    VideoInfo info;
    Profile profile;
    std::vector<PlannedSheet> sheets;
    int lastPart = 0;        // of all sheets of the video, also when only some are drawn, as the preview does
    int frameBorder = 0;     // the white border around each frame, in pixels
    bool keepShape = false;  // tiles of 16:9: the frame keeps the shape of the video, with bars around it

    std::vector<int> parts() const;
    // The bars of keepShape, unless the background is to show there
    std::optional<QColor> bars() const;
};

// Both throw GridError or ValueError when the sheets cannot be made; planSheets, which reads the video, also ToolError,
// VideoInfoError and Cancelled
SheetPlan planSheets(const Video &video, const Profile &profile, const StopSignal &signal);
// For a video whose details are known already, or made up for the drawing pane (D-029)
SheetPlan planForInfo(const Video &video, const VideoInfo &info, const Profile &profile);

}  // namespace thumbnails
