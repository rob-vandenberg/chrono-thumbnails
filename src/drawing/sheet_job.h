// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "drawing/sheet_plan.h"
#include "engine/sheet_files.h"

#include <functional>

// --- Version ------------------------------------------------------------
// sheet_job.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The work for one video: its frames are taken, its sheets drawn and saved where the settings say (D-026).
namespace thumbnails {

using Progress = std::function<void(int done, int total)>;

struct Sheet {
    QImage image;
    int part = 0;
    std::vector<Frame> shots;      // in time order, for the frame files
    std::vector<FrameMark> marks;  // for the block behind the picture
};

// Draws the sheets one by one and hands each over as soon as it is drawn. A frame two sheets share is taken once, and a
// frame no later sheet needs is let go. Throws ToolError, ValueError or Cancelled
void drawSheets(const SheetPlan &plan, const StopSignal &signal, const Progress &progress, const std::function<void(const Sheet &)> &drawn);

struct SheetResult {
    QStringList sheets;      // every sheet saved, or every one that exists for a skipped video
    QStringList frameFiles;  // (D-027)
    QStringList notes;       // problems that did not stop the video, such as a date that could not be set
    bool skipped = false;
};

// Where the sheets of a video by web address go without a folder of the person's own (D-027)
QString internetFolder();

// Throws a PersonError with the reason, or Cancelled; a video that fails or is cancelled keeps none of its files. It fails
// too when it takes longer than the longest time for one sheet (D-017)
SheetResult makeSheet(const Video &video, const Profile &profile, const FieldValues &program, const RunSignal &signal, const RunStart &started,
                      const Progress &progress = {});

}  // namespace thumbnails
