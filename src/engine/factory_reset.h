// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/texts.h"

// --- Version ------------------------------------------------------------
// factory_reset.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// Deletes the settings folder with everything in it, the profiles too, and nothing outside it (D-032). A file that cannot be
// deleted is skipped. Throws ValueError for a folder that is not called as the settings folder is
void deleteAllSettings(const QString &folder);

}  // namespace thumbnails
