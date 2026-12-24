// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QSet>
#include <QStringList>

// --- Version ------------------------------------------------------------
// file_list.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

struct FolderEntries {
    QStringList folders;  // names; a link to a folder is not among them, so no walk goes round
    QStringList files;    // names, in order
    QString problem;      // why the folder could not be read; empty when it could
};

FolderEntries entriesOf(const QString &folder);

struct FileList {
    QStringList videos;    // each file once, also when given in two spellings or through a link; sorted by path
    QStringList problems;  // a line per folder or file that could not be used
};

// The chosen files, and the video files in the chosen folders by their extension; a folder that cannot be read is reported
// and the rest is still found
FileList collectVideos(const QStringList &files, const QStringList &folders, bool includeSubfolders, const QSet<QString> &extensions);

}  // namespace thumbnails
