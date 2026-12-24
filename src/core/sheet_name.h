// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/texts.h"
#include "core/web_address.h"

#include <QStringList>

#include <optional>

// --- Version ------------------------------------------------------------
// sheet_name.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Where and under which name a sheet is saved (D-026). It touches no file. Every name it makes is checked against the
// rules of the system, so a name the system does not allow fails only that video.
namespace thumbnails {

class SheetNameError : public PersonError { using PersonError::PersonError; };

enum class Naming { VideoName, FolderName, FolderAndFile };

inline constexpr int LastCopy = 9999;
inline constexpr int LastRun = 999999;
inline constexpr bool OnWindows =
#ifdef Q_OS_WIN
    true;
#else
    false;
#endif

struct NamingRules {
    std::optional<QString> ownFolder;  // the folder for the sheets; nothing: next to the video
    bool preserveFolders = false;      // the video's own folders are made again inside it
    bool folderPerRun = false;
    bool folderPerJob = false;
    Naming naming = Naming::VideoName;
    bool removeExtension = false;
    QString suffix;
    bool numbered = false;  // a new sheet gets a number while its name is taken
    bool preventCollisions = false;
    QString extension = QStringLiteral("jpg");
    bool sourceKept = true;  // whether the picture format can hold the video it was made from
    bool windows = OnWindows;
};

// Why this cannot be one file or folder name, a sentence with the fields {what} and {name}; empty when it can
QString nameProblem(const QString &name, bool windows = OnWindows);
// The name every combined picture of the run is named after (D-027)
QString combinedName(const Video &first, const QString &firstSheet);
QString runFolderName(int number);
// The names tried for the folder of one job, in order
QStringList jobFolderNames(const QString &base);
QStringList preservedFolders(const QString &video, const QString &mount);
// The folder of this video's sheets, before the folder of the run and of the job. The mount is the disk it sits on
QString baseFolder(const QString &video, const NamingRules &rules, const QString &mount = {});
QString sheetFolder(const QString &base, const std::optional<QString> &runFolder, const std::optional<QString> &jobFolder, bool windows = OnWindows);
// The name without part, number and extension
QString sheetBase(const QString &video, const NamingRules &rules, const QString &tag = {});
QString partText(int part);
QString partStamp(int part, int parts);
QString schemeNumbered(const QString &base, int number);
// The full name; the number is the one a taken name gets, nothing for none
QString sheetFileName(const QString &base, std::optional<int> number, const NamingRules &rules);
// The path the place and the name are worked out from: the video itself, or a file in the folder for web addresses
QString standInPath(const Video &video, const NamingRules &rules, const QString &internetFolder);
QString frameBase(const QString &sheet, int index, std::optional<double> seconds = {});
QString combinedBase(const QString &folderName, int pack = 0);

}  // namespace thumbnails
