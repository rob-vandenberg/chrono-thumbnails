// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/settings_folder.h"

#include "core/disk_files.h"
#include "core/paths.h"

#include <QDir>
#include <QFileInfo>
#include <QSaveFile>
#include <QStringDecoder>

#include <algorithm>
#include <cerrno>
#include <initializer_list>
#ifdef Q_OS_WIN
#include <qt_windows.h>
#endif

// --- Version ------------------------------------------------------------
// settings_folder.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

QString settingsFolder(bool windows)
{
    const QString name = QString::fromLatin1(SettingsFolderName);
    const QString configured = QDir::fromNativeSeparators(qEnvironmentVariable("XDG_CONFIG_HOME"));
    if (!configured.isEmpty())
        return paths::joined(configured, name);
    const QString before = QDir::homePath() + "/.config/"_L1 + name;
    if (!windows)
        return before;
    QString roaming = QDir::fromNativeSeparators(qEnvironmentVariable("APPDATA"));
    if (roaming.isEmpty())
        roaming = QDir::homePath() + "/AppData/Roaming"_L1;
    const QString folder = paths::joined(roaming, name);
    if (!QFileInfo::exists(folder) && QFileInfo(before).isDir()) {
        // When it cannot be moved it stays in use, so no setting or profile is lost
        if (!QDir().mkpath(roaming) || !QDir().rename(before, folder))
            return before;
    }
    return folder;
}

QString profileFolder()
{
    return settingsFolder() + "/profiles"_L1;
}

QString settingsFile()
{
    return settingsFolder() + "/settings.json"_L1;
}

QString reasonOf(const QFileDevice &file)
{
    // Qt calls every file that does not open the same; the system's own words, which it keeps, tell them apart
    const auto isSaid = [said = file.errorString()](std::initializer_list<int> codes) {
        return std::any_of(codes.begin(), codes.end(), [&said](int code) { return said == qt_error_string(code); });
    };
#ifdef Q_OS_WIN
    const bool isMissing = isSaid({ERROR_FILE_NOT_FOUND, ERROR_PATH_NOT_FOUND});
    const bool isRefused = isSaid({ERROR_ACCESS_DENIED, ERROR_WRITE_PROTECT});
    const bool isFull = isSaid({ERROR_DISK_FULL, ERROR_HANDLE_DISK_FULL});
    const bool isFolder = false;
#else
    const bool isMissing = isSaid({ENOENT});
    const bool isRefused = isSaid({EACCES, EPERM});
    const bool isFull = isSaid({ENOSPC});
    const bool isFolder = isSaid({EISDIR});
#endif
    if (QFileInfo(file.fileName()).isDir() || isFolder)
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "it is a folder, not a file"));
    if (isFull || file.error() == QFileDevice::ResourceError)
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the disk is full"));
    if (isRefused || file.error() == QFileDevice::PermissionsError)
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "there is no permission for it"));
    if (isMissing)
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the file is not there"));
    return file.error() == QFileDevice::NoError && !disk::hasOldLetters(file.fileName()) ? translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "an unknown error")) : file.errorString();
}

QString readText(const QString &path)
{
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly))
        throw FileError(reasonOf(file));
    const QByteArray data = file.readAll();
    if (file.error() != QFileDevice::NoError)
        throw FileError(reasonOf(file));
    QStringDecoder decoder(QStringDecoder::Utf8, QStringDecoder::Flag::Stateless);
    const QString text = decoder(data);
    if (decoder.hasError())
        throw FileError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "it is not a text file")));
    return text;
}

void writeText(const QString &path, const QString &text)
{
    QDir().mkpath(paths::folderOf(path));  // when it fails, the file cannot be opened and says why
    QSaveFile file(path);
    if (!file.open(QIODevice::WriteOnly))
        throw FileError(reasonOf(file));
    file.write(text.toUtf8());
    if (!file.commit())
        throw FileError(reasonOf(file));
}

}  // namespace thumbnails
