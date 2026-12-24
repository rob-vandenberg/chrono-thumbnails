// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QString>

#include <vector>

// --- Version ------------------------------------------------------------
// seeded_order.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// The numbers in an order drawn from the seed. The Python version drew it with that language's own generator; this is the
// same calculation (a Mersenne Twister seeded with the text and its SHA-512), so a video keeps the sheet it had.
void shuffleBySeed(std::vector<int> &numbers, const QString &seed);

}  // namespace thumbnails
