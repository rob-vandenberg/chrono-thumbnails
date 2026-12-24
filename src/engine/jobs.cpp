// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/jobs.h"

// --- Version ------------------------------------------------------------
// jobs.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

QString programFault(const std::exception &error)
{
    qCritical("a fault of the program: %s", error.what());
    return QString::fromLocal8Bit(error.what());
}

}  // namespace thumbnails
