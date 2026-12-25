// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QDateTime>
#include <QFile>
#include <QString>

#include <filesystem>

// --- Version ------------------------------------------------------------
// disk_files.h 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: Initial release: file names in the letters of an old system
// The files on the disk by their exact names. A name on Linux is a row of bytes, and one in the letters of an old system is no
// UTF-8: Qt loses its bytes and cannot open it. Here every byte that is no UTF-8 is one QChar from U+DC80 to U+DCFF, which stands
// in no proper text and is shown as the replacement sign, so such a name goes through the program unchanged.
namespace thumbnails::disk {

// Whether the text holds such bytes; never on Windows, where a name is a row of QChars
bool hasOldLetters(const QString &text);
QString withoutOldLetters(const QString &text);
QByteArray bytesOf(const QString &text);
QString textOf(const QByteArray &bytes);
std::filesystem::path pathOf(const QString &path);
QString textOfPath(const std::filesystem::path &path);

bool exists(const QString &path);
bool isFile(const QString &path);
bool isFolder(const QString &path);
bool isLink(const QString &path);
qint64 sizeOf(const QString &path);
QDateTime changedAt(const QString &path);
// The full path without links; empty when there is no such file
QString canonical(const QString &path);

// A file by its exact name. A failure leaves the system's own words in errorString(), as QFile does.
class File : public QFile {
public:
    explicit File(const QString &path) : QFile(path), m_path(path) {}
    bool open(OpenMode mode) override;
    bool removeFromDisk();

private:
    QString m_path;
};

}  // namespace thumbnails::disk
