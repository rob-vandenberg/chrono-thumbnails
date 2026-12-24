// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "drawing/save_picture.h"

#include "config/settings_folder.h"
#include "core/paths.h"
#include "engine/sheet_files.h"

#include <QCoreApplication>
#include <QFile>
#include <QFileInfo>
#include <QImageReader>
#include <QImageWriter>
#include <QThread>

#include <filesystem>

// --- Version ------------------------------------------------------------
// save_picture.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

const QString SourceKey = u"ChronoThumbnailsSource"_s;  // without spaces: Qt reads only such keys back from JPEG and PNG

}  // namespace

QString readSource(const QString &path)
{
    return QImageReader(path).text(SourceKey);
}

void savePicture(const QImage &image, const QString &path, const FieldValues &program, const QString &source, const QByteArray &block)
{
    const QString folder = paths::folderOf(path);
    const QString format = program.text("output_format"_L1);
    // A short name, however long that of the video is
    QFile file(paths::joined(folder, u".chrono-thumbnails-%1-%2.saving"_s.arg(QCoreApplication::applicationPid())
                                         .arg(quintptr(QThread::currentThreadId()))));
    QString problem;
    if (!file.open(QIODevice::WriteOnly))
        refuseSaving(folder, reasonOf(file));
    QImageWriter writer(&file, format.toLatin1());
    if (format == "jpg"_L1)
        writer.setQuality(program.whole("jpeg_quality"_L1));
    if (!source.isEmpty())
        writer.setText(SourceKey, source);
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
        std::filesystem::rename(QFileInfo(file).filesystemFilePath(), QFileInfo(path).filesystemFilePath(), error);
        if (error)
            problem = QString::fromLocal8Bit(error.message());
    }
    if (!problem.isEmpty()) {
        file.remove();
        refuseSaving(folder, problem);
    }
}

}  // namespace thumbnails
