// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/sheet_name.h"

#include <QFileDevice>

// --- Version ------------------------------------------------------------
// settings_folder.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Where the settings and the profiles stand (D-012), and reading and writing a file there.
namespace thumbnails {

// A file that cannot be read or written; the message is the reason in plain words
class FileError : public PersonError { using PersonError::PersonError; };

// The folder's own name; Factory reset deletes only a folder of this name
inline constexpr char SettingsFolderName[] = "chrono-thumbnails";

// XDG_CONFIG_HOME when set, else ~/.config, or %APPDATA% on Windows. A Windows folder of before 0.0.49 is moved there once
QString settingsFolder(bool windows = OnWindows);
QString profileFolder();
QString settingsFile();

QString reasonOf(const QFileDevice &file);
// The text of a file in UTF-8; throws FileError
QString readText(const QString &path);
// Written beside its place first and then put there, so no half file is ever left; throws FileError
void writeText(const QString &path, const QString &text);

}  // namespace thumbnails
