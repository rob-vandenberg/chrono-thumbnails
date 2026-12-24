// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QColor>
#include <QFont>
#include <QSettings>
#include <QString>
#include <QStringList>

#include <optional>

class QWidget;

// --- Version ------------------------------------------------------------
// own_windows.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// The windows that ask for a file, a folder, a colour or a text, all drawn by the program itself. A file window keeps its place
// and size under a key of its own (D-034); `windows` holds them. Every one gives nothing when the person leaves it.

inline const char *const Pictures = QT_TRANSLATE_NOOP("ChronoThumbnails", "Pictures (*.png *.jpg *.jpeg *.bmp *.webp);;All files (*)");

struct FileQuestion {
    QString title;
    QString start;    // the folder it opens in, or the file it proposes
    QString filters;  // of the kinds of files
    QString place;
};

// The settings that keep the places; set once at the start
void keepPlacesIn(QSettings *windows);

QString askOpenFile(QWidget *parent, const FileQuestion &question);
QStringList askOpenFiles(QWidget *parent, const FileQuestion &question);
QString askSaveFile(QWidget *parent, const FileQuestion &question, const QString &suffix = {});
// The folder and, in the same window, whether its subfolders count; `subfolders` changes only with a folder
QString askFolder(QWidget *parent, const FileQuestion &question, bool &subfolders);

std::optional<QColor> askColour(QWidget *parent, const QColor &colour);
// One line of text
std::optional<QString> askText(QWidget *parent, const QString &title, const QString &label, const QString &start);
// Several lines
std::optional<QString> askLines(QWidget *parent, const QString &title, const QString &label);

void tell(QWidget *parent, const QString &title, const QString &text);
bool askYesNo(QWidget *parent, const QString &title, const QString &text);

}  // namespace thumbnails
