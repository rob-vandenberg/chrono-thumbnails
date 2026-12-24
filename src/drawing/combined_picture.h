// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/field_values.h"
#include "engine/run_signal.h"

// --- Version ------------------------------------------------------------
// combined_picture.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// The sheets of a run in one picture, or in one per pack of so many sheets, each at its own size, in the folder of the first
// sheet (D-027). Gives the files saved; throws a PersonError with the reason, or Cancelled
QStringList combineSheets(const QStringList &sheets, const FieldValues &program, const QString &background, const QString &folderName,
                          const StopSignal &signal);

}  // namespace thumbnails
