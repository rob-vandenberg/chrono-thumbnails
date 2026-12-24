// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QSet>
#include <QString>
#include <QStringList>

// --- Version ------------------------------------------------------------
// video_names.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Which files count as videos (D-017): the extensions the program knows, and the ones the person ticked.
namespace thumbnails {

// Every extension the program knows, small letters with a dot, in the order they are shown
const QStringList &knownExtensions();
// The extension of a file name in small letters with its dot; empty when it has none
QString extensionOf(const QString &name);
// The ticked ones from the text they are kept in; an empty text gives them all, so a video can always be added
QSet<QString> chosenExtensions(const QString &text);
QString extensionsText(const QSet<QString> &extensions);
// Whether a picture format can hold the video its sheet was made from (D-026)
bool formatHoldsSource(const QString &format);

}  // namespace thumbnails
