// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/profile.h"
#include "core/simple_grid.h"
#include "core/special_grid.h"
#include "core/timeline.h"
#include "core/web_address.h"

// --- Version ------------------------------------------------------------
// sheet_rules.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The rules of a sheet from the fields of its profile.
namespace thumbnails {

TimelineRules timelineRules(const Profile &profile);
SimpleGridRules simpleRules(const Profile &profile);
// The layout that Use chooses: a preset, the Construction Set or a slot (D-023); throws GridError naming the set
SpecialLayout specialLayout(const Profile &profile);
// What Shuffle draws its order from: the same video gets the same order in every run (D-024)
QString videoSeed(const Video &video, double durationSeconds);
// The largest size of the video's shape inside the tile
std::pair<int, int> fittedSize(int videoWidth, int videoHeight, int tileWidth, int tileHeight);

}  // namespace thumbnails
