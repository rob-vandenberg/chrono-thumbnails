// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/field_values.h"
#include "config/shortcuts.h"

#include <QList>
#include <QMap>

// --- Version ------------------------------------------------------------
// settings.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The settings of the program itself (D-017, D-029), kept in settings.json. A missing or damaged file gives the defaults, and
// a bad value falls back to its default with a line for the person.
namespace thumbnails {

int defaultParallel();

struct Settings {
    QString lastFolder;
    bool includeSubfolders = true;
    QString lastProfile;
    int parallelVideos = defaultParallel();
    QList<int> itemColumns;               // the widths of the item list's columns; empty gives the program's own
    QMap<QString, QString> windowPlaces;  // where each window stood, by a fixed key of its own, as base64
    bool sketchOpen = true;               // the drawing pane of the Settings window
    int sketchWidth = 0;                  // 0 gives its own
    int sketchSeconds = 5400;             // the length of the video it draws for
    QString sketchShape = QStringLiteral("16:9");
    Shortcuts shortcuts = defaultShortcuts();
    FieldValues program{FieldValues::Of::Program};
    QStringList problems;          // one line per value that fell back to its default; never saved
    QJsonObject unknown;           // entries this version does not have, kept unchanged
    QJsonObject unknownProgram;
    QJsonObject unknownEnvironment;

    bool operator==(const Settings &) const = default;
};

Settings loadSettings();
// Throws FileError
void saveSettings(const Settings &settings);

}  // namespace thumbnails
