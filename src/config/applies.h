// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/fields.h"

#include <functional>
#include <optional>

// --- Version ------------------------------------------------------------
// applies.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Which settings do nothing with the others as they stand, and why (D-029): the Settings window greys them out and says why.
namespace thumbnails {

using CurrentValue = std::function<FieldValue(const char *key)>;

// Why this field does nothing as things stand, not translated yet; nothing when it counts
std::optional<const char *> idleReason(const QString &key, const CurrentValue &current);
// The same for one answer of a choice
std::optional<const char *> idleOptionReason(const QString &key, const QString &answer, const CurrentValue &current);

}  // namespace thumbnails
