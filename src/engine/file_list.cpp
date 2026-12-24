// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/file_list.h"

#include "core/texts.h"
#include "core/video_names.h"

#include <QDir>
#include <QFileInfo>

#include <algorithm>
#include <filesystem>

// --- Version ------------------------------------------------------------
// file_list.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

QString resolved(const QString &path)
{
    const QString canonical = QFileInfo(path).canonicalFilePath();
    return canonical.isEmpty() ? QFileInfo(path).absoluteFilePath() : canonical;
}

void searchFolder(const QString &folder, bool includeSubfolders, const QSet<QString> &extensions, QSet<QString> &found, QStringList &problems)
{
    const FolderEntries entries = entriesOf(folder);
    if (!entries.problem.isEmpty())
        problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{filename}: cannot be read"), {{"filename", QDir::toNativeSeparators(folder)}}));
    for (const QString &name : entries.files) {
        const QString path = QDir(folder).filePath(name);
        if (!extensions.contains(extensionOf(name)))
            continue;
        if (QFileInfo(path).isFile())
            found.insert(resolved(path));
        else if (name.contains(QChar::ReplacementCharacter))  // a name in the letters of an old system, which Qt cannot open
            problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{filename}: cannot be read"), {{"filename", QDir::toNativeSeparators(path)}}));
    }
    if (!includeSubfolders)
        return;
    for (const QString &name : entries.folders)
        searchFolder(QDir(folder).filePath(name), true, extensions, found, problems);
}

}  // namespace

FolderEntries entriesOf(const QString &folder)
{
    FolderEntries entries;
    std::error_code error;
    std::filesystem::directory_iterator entry(QFileInfo(folder).filesystemFilePath(), error);
    for (const std::filesystem::directory_iterator end; !error && entry != end; entry.increment(error)) {
        std::error_code unknown;
        const QString name = QFileInfo(entry->path()).fileName();
        if (!entry->is_directory(unknown))
            entries.files.append(name);
        else if (!entry->is_symlink(unknown))
            entries.folders.append(name);
    }
    if (error)
        entries.problem = QString::fromLocal8Bit(error.message());
    entries.folders.sort();
    entries.files.sort();
    return entries;
}

FileList collectVideos(const QStringList &files, const QStringList &folders, bool includeSubfolders, const QSet<QString> &extensions)
{
    FileList list;
    QSet<QString> found;
    for (const QString &file : files) {
        if (QFileInfo(file).isFile())
            found.insert(resolved(file));
        else
            list.problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{file}: not found"), {{"file", QDir::toNativeSeparators(file)}}));
    }
    for (const QString &folder : folders) {
        if (QFileInfo(folder).isDir())
            searchFolder(folder, includeSubfolders, extensions, found, list.problems);
        else
            list.problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{folder}: not a folder"), {{"folder", QDir::toNativeSeparators(folder)}}));
    }
    list.videos = found.values();
    // Folder by folder: the end of a folder's name sorts before every character a longer name goes on with
    // On Windows capitals and small letters are the same in a name
    std::ranges::sort(list.videos, {}, [](QString path) {
#ifdef Q_OS_WIN
        path = path.toLower();
#endif
        return path.replace(u'/', QChar(1));
    });
    return list;
}

}  // namespace thumbnails
