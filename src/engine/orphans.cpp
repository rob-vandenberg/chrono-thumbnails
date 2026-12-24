// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/orphans.h"

#include "config/settings_folder.h"
#include "core/paths.h"
#include "engine/file_list.h"

#include <QDir>
#include <QFileInfo>

// --- Version ------------------------------------------------------------
// orphans.cpp 4.0.162

// --- Version history ----------------------------------------------------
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
    const QDir folder(paths::folderOf(video));
    if (!folder.exists() || folder.isEmpty(QDir::AllEntries | QDir::Hidden | QDir::System | QDir::NoDotAndDotDot))
        return false;
    return !QFileInfo::exists(video);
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
        QFile file(path);
        if (file.remove())
            result.deleted.append(path);
        else
            result.problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{path}: could not be deleted ({value})"),
                                              {{"path", QDir::toNativeSeparators(path)}, {"value", reasonOf(file)}}));
    }
    return result;
}

}  // namespace thumbnails
