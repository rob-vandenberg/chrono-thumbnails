// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "engine/run_signal.h"
#include "engine/sheet_files.h"

// --- Version ------------------------------------------------------------
// orphans.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Deletes the sheets whose video is gone (D-026), in the folder for the sheets. A picture that holds no video is never
// touched, and one whose video's folder cannot be reached or is empty is kept: a share may not be mounted at that moment.
namespace thumbnails {

// The folder to go through; empty when the settings ask for nothing
QString orphanFolder(const FieldValues &program);
bool isOrphan(const QString &source);

struct DeletedOrphans {
    QStringList deleted;
    QStringList problems;  // a line per folder that could not be read and per picture that could not be deleted
};

QStringList orphanPictures(const QString &folder, const SourceReader &readSource, const StopSignal &signal, QStringList &problems);
// A cancel stops it at once; what was deleted until then is told
DeletedOrphans deleteOrphans(const QString &folder, const SourceReader &readSource, const StopSignal &signal);

}  // namespace thumbnails
