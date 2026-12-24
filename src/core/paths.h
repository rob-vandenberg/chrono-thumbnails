// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QString>
#include <QStringList>

// --- Version ------------------------------------------------------------
// paths.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The parts of a path, without touching the disk. Paths have / between their parts on every system.
namespace thumbnails::paths {

QString nameOf(const QString &path);
// The name without its last extension; a name such as .hidden or "clip." has none
QString stemOf(const QString &name);
QString folderOf(const QString &path);
// The top of the path: / , C:/ or //server/share/
QString rootOf(const QString &path);
bool isAbsolute(const QString &path);
QString joined(const QString &folder, const QString &name);
// Whether the folder is the outer one or lies in it
bool isInside(const QString &folder, const QString &outer);
// The parts of the folder below the outer one; empty when it is the outer one itself
QStringList partsBelow(const QString &folder, const QString &outer);

}  // namespace thumbnails::paths
