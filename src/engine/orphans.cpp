// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/orphans.h"

#include "config/settings_folder.h"
#include "core/disk_files.h"
#include "core/paths.h"
#include "engine/file_list.h"

#include <QDir>
#include <QFileInfo>

#include <algorithm>
#include <filesystem>

// --- Version ------------------------------------------------------------
// orphans.cpp 4.0.164

// --- Version history ----------------------------------------------------
// v4.0.164: A sheet keeps the exact name of its video, also with two spaces after each other
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

bool isPicture(const QString &name)
{
    static const QStringList suffixes{u"jpg"_s, u"jpeg"_s, u"bmp"_s, u"png"_s, u"tiff"_s, u"tif"_s};
    return suffixes.contains(QFileInfo(name).suffix().toLower());
}

void search(const QString &folder, const SourceReader &readSource, const StopSignal &signal, QStringList &found, QStringList &problems)
{
    signal.checkPoint();
    const FolderEntries entries = entriesOf(folder);
    if (!entries.problem.isEmpty())
        problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{path}: could not be read ({value})"),
                                   {{"path", QDir::toNativeSeparators(folder)}, {"value", entries.problem}}));
    for (const QString &name : entries.files) {
        signal.checkPoint();
        const QString path = paths::joined(folder, name);
        if (isPicture(name) && isOrphan(readSource(path)))
            found.append(path);
    }
    for (const QString &name : entries.folders)
        search(paths::joined(folder, name), readSource, signal, found, problems);
}

// Whether the folder holds a video of which a sheet of an older version says this: such a sheet has one plain space for every row
// of spaces, and the Python version left out the letters of an old system. So it may name a file that never was.
bool isKnownByLess(const QString &video)
{
    const QString folder = paths::folderOf(video);
    const FolderEntries entries = entriesOf(folder);
    return std::ranges::any_of(entries.files, [&](const QString &file) { return disk::withoutOldLetters(paths::joined(folder, file)).simplified() == video; });
}

}  // namespace

QString orphanFolder(const FieldValues &program)
{
    if (!program.flag("delete_orphans"_L1) || !program.flag("own_folder_on"_L1))
        return {};
    return QDir::fromNativeSeparators(program.text("own_folder"_L1).trimmed());
}

bool isOrphan(const QString &source)
{
    if (source.isEmpty() || webAddress(source))
        return false;
    const QString video = QDir::fromNativeSeparators(source);
    if (video.contains(QChar::ReplacementCharacter))  // letters of its name are lost, so nobody can tell whether it is there
        return false;
    const QString folder = paths::folderOf(video);
    std::error_code error;
    if (!disk::isFolder(folder) || std::filesystem::is_empty(disk::pathOf(folder), error) || error)
        return false;
    return !disk::exists(video) && !isKnownByLess(video);
}

QStringList orphanPictures(const QString &folder, const SourceReader &readSource, const StopSignal &signal, QStringList &problems)
{
    QStringList found;
    try {
        search(folder, readSource, signal, found, problems);
    } catch (const Cancelled &) {
        // what was found until now
    }
    return found;
}

DeletedOrphans deleteOrphans(const QString &folder, const SourceReader &readSource, const StopSignal &signal)
{
    DeletedOrphans result;
    for (const QString &path : orphanPictures(folder, readSource, signal, result.problems)) {
        signal.waitWhileHeld();
        if (signal.isStopped())
            break;
        disk::File file(path);
        if (file.removeFromDisk())
            result.deleted.append(path);
        else
            result.problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{path}: could not be deleted ({value})"),
                                              {{"path", QDir::toNativeSeparators(path)}, {"value", reasonOf(file)}}));
    }
    return result;
}

}  // namespace thumbnails
