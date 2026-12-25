// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/disk_files.h"

#include <QFileInfo>

#ifdef Q_OS_UNIX
#include <cerrno>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

// --- Version ------------------------------------------------------------
// disk_files.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: Initial release: file names in the letters of an old system
namespace thumbnails::disk {

namespace {

constexpr char16_t OldByte = 0xDC00;  // and the byte itself, from 0x80 on

// The place of the next byte of an old name, from `from` on; the size of the text when there is none
qsizetype nextOldByte(const QString &text, qsizetype from)
{
#ifdef Q_OS_UNIX
    for (qsizetype at = from; at < text.size(); ++at) {
        if (text[at].isHighSurrogate() && at + 1 < text.size() && text[at + 1].isLowSurrogate())
            ++at;  // a character of two halves
        else if (text[at] >= QChar(OldByte + 0x80) && text[at] <= QChar(OldByte + 0xFF))
            return at;
    }
#else
    Q_UNUSED(from)
#endif
    return text.size();
}

#ifdef Q_OS_UNIX
bool look(const QString &path, struct stat &found)
{
    return stat(bytesOf(path).constData(), &found) == 0;
}
#endif

}  // namespace

bool hasOldLetters(const QString &text)
{
    return nextOldByte(text, 0) < text.size();
}

QString withoutOldLetters(const QString &text)
{
    QString rest;
    for (qsizetype from = 0; from < text.size();) {
        const qsizetype old = nextOldByte(text, from);
        rest += QStringView(text).mid(from, old - from);
        from = old + 1;
    }
    return rest;
}

QByteArray bytesOf(const QString &text)
{
    QByteArray bytes;
    for (qsizetype from = 0; from < text.size();) {
        const qsizetype old = nextOldByte(text, from);
        bytes += QStringView(text).mid(from, old - from).toUtf8();
        if (old < text.size())
            bytes += char(text[old].unicode() - OldByte);
        from = old + 1;
    }
    return bytes;
}

QString textOf(const QByteArray &bytes)
{
#ifdef Q_OS_UNIX
    if (!QByteArrayView(bytes).isValidUtf8()) {
        QString text;
        for (qsizetype at = 0; at < bytes.size();) {
            const auto first = uchar(bytes[at]);
            const qsizetype length = first < 0x80 ? 1 : first < 0xE0 ? 2 : first < 0xF0 ? 3 : 4;
            const QByteArrayView character = QByteArrayView(bytes).sliced(at, qMin(length, bytes.size() - at));
            if (character.isValidUtf8()) {
                text += QString::fromUtf8(character);
                at += character.size();
            } else {
                text += QChar(OldByte + first);
                ++at;
            }
        }
        return text;
    }
#endif
    return QString::fromUtf8(bytes);
}

std::filesystem::path pathOf(const QString &path)
{
#ifdef Q_OS_UNIX
    return std::filesystem::path(bytesOf(path).toStdString());
#else
    return QFileInfo(path).filesystemFilePath();
#endif
}

QString textOfPath(const std::filesystem::path &path)
{
#ifdef Q_OS_UNIX
    return textOf(QByteArray::fromStdString(path.native()));
#else
    return QFileInfo(path).filePath();
#endif
}

bool exists(const QString &path)
{
#ifdef Q_OS_UNIX
    if (struct stat found; hasOldLetters(path))
        return look(path, found);
#endif
    return QFileInfo::exists(path);
}

bool isFile(const QString &path)
{
#ifdef Q_OS_UNIX
    if (struct stat found; hasOldLetters(path))
        return look(path, found) && S_ISREG(found.st_mode);
#endif
    return QFileInfo(path).isFile();
}

bool isFolder(const QString &path)
{
#ifdef Q_OS_UNIX
    if (struct stat found; hasOldLetters(path))
        return look(path, found) && S_ISDIR(found.st_mode);
#endif
    return QFileInfo(path).isDir();
}

bool isLink(const QString &path)
{
#ifdef Q_OS_UNIX
    if (struct stat found; hasOldLetters(path))
        return lstat(bytesOf(path).constData(), &found) == 0 && S_ISLNK(found.st_mode);
#endif
    return QFileInfo(path).isSymLink();
}

qint64 sizeOf(const QString &path)
{
#ifdef Q_OS_UNIX
    if (struct stat found; hasOldLetters(path))
        return look(path, found) ? qint64(found.st_size) : 0;
#endif
    return QFileInfo(path).size();
}

QDateTime changedAt(const QString &path)
{
#ifdef Q_OS_UNIX
    if (struct stat found; hasOldLetters(path))
        return look(path, found) ? QDateTime::fromMSecsSinceEpoch(qint64(found.st_mtim.tv_sec) * 1000 + found.st_mtim.tv_nsec / 1000000) : QDateTime();
#endif
    return QFileInfo(path).lastModified();
}

QString canonical(const QString &path)
{
#ifdef Q_OS_UNIX
    std::error_code error;  // a link in proper letters may lead to a name in old ones
    const std::filesystem::path found = std::filesystem::canonical(pathOf(path), error);
    return error ? QString() : textOfPath(found);
#else
    return QFileInfo(path).canonicalFilePath();
#endif
}

bool File::open(OpenMode mode)
{
#ifdef Q_OS_UNIX
    if (hasOldLetters(m_path)) {
        int flags = O_CLOEXEC;
        if (mode.testFlag(WriteOnly))  // the program never reads and writes one file at once
            flags |= O_WRONLY | O_CREAT | (mode.testFlag(NewOnly) ? O_EXCL : O_TRUNC);
        const int handle = ::open(bytesOf(m_path).constData(), flags, 0666);
        if (handle < 0) {
            setErrorString(qt_error_string(errno));
            return false;
        }
        return QFile::open(handle, mode & ~OpenMode(NewOnly), AutoCloseHandle);
    }
#endif
    return QFile::open(mode);
}

bool File::removeFromDisk()
{
#ifdef Q_OS_UNIX
    if (hasOldLetters(m_path)) {
        close();
        if (::unlink(bytesOf(m_path).constData()) == 0)
            return true;
        setErrorString(qt_error_string(errno));
        return false;
    }
#endif
    return QFile::remove();
}

}  // namespace thumbnails::disk
