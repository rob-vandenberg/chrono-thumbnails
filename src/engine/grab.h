// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/video_info.h"
#include "core/web_address.h"
#include "engine/run_signal.h"

// --- Version ------------------------------------------------------------
// grab.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Reads a video and takes its frames, upright and at the asked size (D-005).
namespace thumbnails {

struct Frame {
    double seconds = 0;
    int width = 0;
    int height = 0;
    QByteArray rgb;  // three bytes per pixel, row by row from the top left
};

// These throw ToolError, VideoInfoError or Cancelled
VideoInfo probeVideo(const Video &video, const StopSignal &signal);
// ffmpeg jumps straight to the position. In some files, such as MPEG-TS with few keyframes, that jump gives no frame; then it
// jumps to an earlier point and decodes forward from there
Frame grabFrame(const Video &video, const VideoInfo &info, double seconds, int width, int height, const StopSignal &signal);
// Black, white or any other single colour, within what the compression leaves (D-024)
bool isSingleColour(const Frame &frame);

}  // namespace thumbnails
