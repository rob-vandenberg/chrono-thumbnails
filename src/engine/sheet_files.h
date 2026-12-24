// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/field_values.h"
#include "core/sheet_name.h"
#include "core/web_address.h"

#include <QDateTime>

#include <functional>
#include <vector>

// --- Version ------------------------------------------------------------
// sheet_files.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The files of the sheets of one video (D-026): their folder, a free name for each, the check for the sheets that exist, and
// the date of the video. Everything that goes wrong is a FileError or a SheetNameError with a message, for that video only.
namespace thumbnails {

NamingRules namingRules(const FieldValues &program, bool windows = OnWindows);

// Where the sheets of one video go, and the name of each without number and extension
struct SheetPlace {
    QString folder;
    QStringList bases;
};

// Tells the videos of one run from those of another: every video of a run shares the folder of the run
using RunStart = QDateTime;

// The disk or share a file sits on, the first mount point above it
QString mountOf(const QString &path);
QString runFolderFor(const QString &parent, const RunStart &started);
// Named after the sheet; another name when a file has that one
QString jobFolderFor(const QString &folder, const QString &base);
// Part 0 is the main sheet, 1 and up the parts of a video with several sheets
SheetPlace sheetPlace(const QString &video, const NamingRules &rules, const RunStart &started, const std::vector<int> &parts = {0},
                      const QString &tag = {});
// The text a saved sheet keeps of its video: the full path as the system writes it, or the address
QString videoSource(const Video &video);

// The source a saved picture holds; empty when it holds none
using SourceReader = std::function<QString(const QString &path)>;

// The existing file of every name of the place, in order; nothing when one is missing. Only the names count, not what the
// files hold, and an empty file is no sheet. The number of a sheet named after its folder is only known while saving, so
// such a place is never complete
std::optional<QStringList> existingSheets(const SheetPlace &place, const NamingRules &rules);

// Throws the FileError of a sheet that cannot be saved in this folder
[[noreturn]] void refuseSaving(const QString &folder, const QString &reason);
void makeFolder(const QString &folder);
// Fails before the first frame is taken, not after the last one
void checkWritable(const QString &folder);

// A file name this video writes to. Until it is let go, no other video takes the name or reads what is in the file.
class HeldName {
public:
    // The name itself when it is free. A taken one is counted up, written over or refused, as the rules say. `scheme` is for a
    // sheet, which gets the number of the naming by folder; a frame file and a combined picture get none
    static HeldName take(const QString &folder, const QString &base, const NamingRules &rules, const QString &source = {},
                         const SourceReader &readSource = {}, bool scheme = false);
    HeldName(HeldName &&other) noexcept;
    HeldName(const HeldName &) = delete;
    HeldName &operator=(const HeldName &) = delete;
    HeldName &operator=(HeldName &&) = delete;
    // Lets the name go. When nothing was saved, the empty file that held the name goes too
    ~HeldName();

    const QString &path() const { return m_path; }
    // An empty file was made here to hold the name
    bool isMade() const { return m_made; }
    void setSaved() { m_saved = true; }

private:
    HeldName(const QString &path, bool made) : m_path(path), m_made(made) {}

    QString m_path;
    bool m_made = false;
    bool m_saved = false;
};

// The sheet gets the date and time of the last change of its video
void copyDate(const QString &video, const QString &sheet);

}  // namespace thumbnails
