// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/video_info.h"
#include "core/web_address.h"

#include <QDate>
#include <QHash>
#include <QStringList>

#include <vector>

// --- Version ------------------------------------------------------------
// header_text.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The header of a sheet as the person types it (D-020): a text with variables such as %filename%.
namespace thumbnails {

struct Variable {
    const char *name;
    const char *meaning;  // for the legend beside the text box, not translated yet
};

const std::vector<Variable> &headerVariables();
inline constexpr char DefaultHeader[] = "File Name  : %filename%\nResolution : %resolution%\nDuration   : %duration%";

// 01:02:05
QString clockText(double seconds);
// The number with these decimals, whatever the language of the computer; with spaces, one between each three digits
QString fixedText(double number, int decimals, bool spaces = false);
// The text of every variable for this video; a detail the file does not hold is an empty text
QHash<QString, QString> variableValues(const Video &video, const VideoInfo &info, bool thousandsWithSpaces = false,
                                       const QDate &today = QDate::currentDate());
// Every variable is replaced in one pass, so a file name that holds the text of one stays as it is
QStringList filledLines(const QString &text, const QHash<QString, QString> &values);

}  // namespace thumbnails
