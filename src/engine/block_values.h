// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/profile.h"
#include "core/sheet_block.h"

// --- Version ------------------------------------------------------------
// block_values.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The fields of the profile and the program under the names of the block a sheet carries (D-028).
namespace thumbnails {

BlockValues profileBlockValues(const Profile &profile);
BlockValues programBlockValues(const FieldValues &program);

}  // namespace thumbnails
