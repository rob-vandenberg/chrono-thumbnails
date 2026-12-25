// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/header_text.h"

#include "core/disk_files.h"
#include "core/texts.h"

#include <QDateTime>
#include <QDir>
#include <QFileInfo>
#include <QRegularExpression>

#include <array>
#include <charconv>
#include <cmath>

// --- Version ------------------------------------------------------------
// header_text.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

const std::vector<Variable> &headerVariables()
{
    static const std::vector<Variable> variables = {
        {"%folder%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Folder")},
        {"%filename%", QT_TRANSLATE_NOOP("ChronoThumbnails", "File name")},
        {"%filesize_gb%", QT_TRANSLATE_NOOP("ChronoThumbnails", "File size in GB")},
        {"%filesize_mb%", QT_TRANSLATE_NOOP("ChronoThumbnails", "File size in MB")},
        {"%filesize_b%", QT_TRANSLATE_NOOP("ChronoThumbnails", "File size in bytes")},
        {"%resolution%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Resolution")},
        {"%fps%", QT_TRANSLATE_NOOP("ChronoThumbnails", "FPS")},
        {"%duration%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Duration")},
        {"%bitrate%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Bitrate")},
        {"%videotech%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Video tech")},
        {"%audiotech%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Audio tech")},
        {"%subtitles%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Subtitles")},
        {"%audiolanguages%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Audio languages")},
        {"%path%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Full path")},
        {"%date%", QT_TRANSLATE_NOOP("ChronoThumbnails", "Today's date")},
        {"%filedate%", QT_TRANSLATE_NOOP("ChronoThumbnails", "File date")},
    };
    return variables;
}

QString clockText(double seconds)
{
    const qint64 whole = qint64(std::max(0.0, seconds));
    return u"%1:%2:%3"_s.arg(whole / 3600, 2, 10, u'0').arg(whole % 3600 / 60, 2, 10, u'0').arg(whole % 60, 2, 10, u'0');
}

QString fixedText(double number, int decimals, bool spaces)
{
    std::array<char, 512> room{};
    const auto end = std::to_chars(room.data(), room.data() + room.size(), number, std::chars_format::fixed, decimals).ptr;
    QString text = QString::fromLatin1(room.data(), end - room.data());
    if (spaces) {
        const qsizetype point = text.indexOf(u'.');
        for (qsizetype at = (point < 0 ? text.size() : point) - 3; at > (number < 0 ? 1 : 0); at -= 3)
            text.insert(at, u' ');
    }
    return text;
}

QHash<QString, QString> variableValues(const Video &video, const VideoInfo &info, bool thousandsWithSpaces, const QDate &today)
{
    QString path = video.text();
    QString fileDate;
    if (!video.isWeb()) {
        const bool isThere = disk::exists(path);
        if (isThere)
            fileDate = disk::changedAt(path).date().toString(Qt::ISODate);
        path = QDir::toNativeSeparators(isThere ? disk::canonical(path) : QDir::cleanPath(QFileInfo(path).absoluteFilePath()));
    }
    QString gigabytes;
    QString megabytes;
    QString bytes;
    if (info.fileSize) {
        const double size = double(*info.fileSize);
        gigabytes = fixedText(size / (1024.0 * 1024 * 1024), 2, thousandsWithSpaces) + " GB"_L1;
        megabytes = fixedText(std::nearbyint(size / (1024.0 * 1024)), 0, thousandsWithSpaces) + " MB"_L1;
        bytes = fixedText(size, 0, thousandsWithSpaces) + " bytes"_L1;
    }
    const auto [width, height] = info.displaySize();
    return {
        {u"%folder%"_s, video.isWeb() ? video.folder() : QDir::toNativeSeparators(video.folder())},
        {u"%filename%"_s, video.name()},
        {u"%filesize_gb%"_s, gigabytes},
        {u"%filesize_mb%"_s, megabytes},
        {u"%filesize_b%"_s, bytes},
        {u"%resolution%"_s, u"%1x%2"_s.arg(width).arg(height)},
        {u"%fps%"_s, info.framesPerSecond ? QString::number(*info.framesPerSecond, 'g', 3) + " fps"_L1 : QString()},
        {u"%duration%"_s, clockText(info.durationSeconds)},
        {u"%bitrate%"_s, info.bitrate ? fixedText(double(*info.bitrate) / 1000000, 2) + " Mb/s"_L1 : QString()},
        {u"%videotech%"_s, info.videoCodec},
        {u"%audiotech%"_s, info.audioCodec && !info.audioCodec->isEmpty() ? *info.audioCodec : u"none"_s},
        {u"%subtitles%"_s, info.hasSubtitles ? u"yes"_s : u"no"_s},
        {u"%audiolanguages%"_s, info.audioLanguages.join(", "_L1)},
        {u"%path%"_s, path},
        {u"%date%"_s, today.toString(Qt::ISODate)},
        {u"%filedate%"_s, fileDate},
    };
}

QStringList filledLines(const QString &text, const QHash<QString, QString> &values)
{
    static const QRegularExpression variable(u"%[a-z_]+%"_s);
    QString typed = text;
    typed.replace("\r\n"_L1, "\n"_L1).replace(u'\r', u'\n');
    QStringList lines = typed.split(u'\n');
    while (!lines.isEmpty() && lines.last().trimmed().isEmpty())
        lines.removeLast();
    for (QString &line : lines) {
        QString filled;
        qsizetype from = 0;
        for (const QRegularExpressionMatch &found : variable.globalMatch(line)) {
            filled += QStringView(line).mid(from, found.capturedStart() - from);
            filled += values.value(found.captured(), found.captured());
            from = found.capturedEnd();
        }
        line = filled + QStringView(line).mid(from);
    }
    return lines;
}

}  // namespace thumbnails
