// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "drawing/save_picture.h"

#include "config/settings_folder.h"
#include "core/disk_files.h"
#include "core/paths.h"
#include "drawing/effects.h"
#include "engine/sheet_files.h"

#include <QCoreApplication>
#include <QImageWriter>
#include <QThread>

#include <filesystem>

// --- Version ------------------------------------------------------------
// save_picture.cpp 4.0.164

// --- Version history ----------------------------------------------------
// v4.0.164: A sheet keeps the exact name of its video, also with two spaces after each other
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

const QString SourceKey = u"ChronoThumbnailsSource"_s;  // without spaces: Qt reads only such keys back from JPEG and PNG
// The same in percent signs, for a name the text above does not hold exactly: Qt makes one plain space of every row of spaces,
// and a picture holds no letters of an old system
const QString ExactSourceKey = u"ChronoThumbnailsExactSource"_s;

}  // namespace

QString readSource(const QString &path)
{
    const PictureReader reader(path);
    const QString exact = reader.text(ExactSourceKey);
    return exact.isEmpty() ? reader.text(SourceKey) : disk::textOf(QByteArray::fromPercentEncoding(exact.toLatin1()));
}

void savePicture(const QImage &image, const QString &path, const FieldValues &program, const QString &source, const QByteArray &block)
{
    const QString folder = paths::folderOf(path);
    const QString format = program.text("output_format"_L1);
    // A short name, however long that of the video is
    const QString hidden = paths::joined(folder, u".chrono-thumbnails-%1-%2.saving"_s.arg(QCoreApplication::applicationPid())
                                                     .arg(quintptr(QThread::currentThreadId())));
    disk::File file(hidden);
    QString problem;
    if (!file.open(QIODevice::WriteOnly))
        refuseSaving(folder, reasonOf(file));
    QImageWriter writer(&file, format.toLatin1());
    if (format == "jpg"_L1)
        writer.setQuality(program.whole("jpeg_quality"_L1));
    if (!source.isEmpty())
        writer.setText(SourceKey, source);
    if (source.simplified() != source || disk::hasOldLetters(source))
        writer.setText(ExactSourceKey, QString::fromLatin1(disk::bytesOf(source).toPercentEncoding()));
    if (!writer.write(image)) {
        problem = file.error() == QFileDevice::NoError ? writer.errorString() : reasonOf(file);
    } else if (!block.isEmpty()) {
        file.seek(file.size());  // TIFF leaves the place elsewhere
        file.write(block);
    }
    file.close();  // before it is renamed, and the last part is written here: a full disk shows only now
    if (problem.isEmpty() && file.error() != QFileDevice::NoError)
        problem = reasonOf(file);
    if (problem.isEmpty()) {
        std::error_code error;
        std::filesystem::rename(disk::pathOf(hidden), disk::pathOf(path), error);
        if (error)
            problem = QString::fromLocal8Bit(error.message());
    }
    if (!problem.isEmpty()) {
        file.removeFromDisk();
        refuseSaving(folder, problem);
    }
}

}  // namespace thumbnails
