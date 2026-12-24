// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QByteArray>

// --- Version ------------------------------------------------------------
// gzip.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

QByteArray gzipped(const QByteArray &data);
// The first bytes of what was packed, never more than `most`; empty for bytes that are no gzip
QByteArray unpacked(const QByteArray &data, qsizetype most);

}  // namespace thumbnails
