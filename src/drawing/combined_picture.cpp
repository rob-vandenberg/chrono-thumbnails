// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "drawing/combined_picture.h"

#include "core/combine.h"
#include "core/paths.h"
#include "drawing/effects.h"
#include "drawing/save_picture.h"
#include "engine/sheet_files.h"

#include <QDir>
#include <QPainter>

#include <limits>

// --- Version ------------------------------------------------------------
// combined_picture.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr qint64 LargestJpegSide = 65535;

QImage readSheet(const QString &path)
{
    PictureReader reader(path);
    const QImage image = reader.read();
    if (image.isNull())
        throw FileError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the sheet {path} could not be read ({errorString})"),
                                   {{"path", QDir::toNativeSeparators(path)}, {"errorString", reader.errorString()}}));
    return image;
}

QImage emptyPicture(const Packing &packing, const QString &format)
{
    const QString width = QString::number(packing.width);
    const QString height = QString::number(packing.height);
    const qint64 side = std::max(packing.width, packing.height);
    if (format == "jpg"_L1 && side > LargestJpegSide)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the combined picture of {width} x {height} pixels is too large for a JPEG file, which holds at most {JPEG_LARGEST_SIDE} pixels a side; choose PNG (File type, Files) or fewer Sheets per picture"),
                                    {{"width", width}, {"height", height}, {"JPEG_LARGEST_SIDE", QString::number(LargestJpegSide)}}));
    QImage picture;
    if (side <= std::numeric_limits<int>::max())
        picture = QImage(int(packing.width), int(packing.height), QImage::Format_RGB32);
    if (picture.isNull())
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the combined picture of {width} x {height} pixels is too large to make on this computer"),
                                    {{"width", width}, {"height", height}}));
    return picture;
}

QImage combined(const QStringList &sheets, bool horizontally, const QString &format, const QColor &background, const StopSignal &signal)
{
    std::vector<QImage> images;
    std::vector<QSize> sizes;
    for (const QString &path : sheets) {
        signal.checkPoint();
        images.push_back(readSheet(path));
        sizes.push_back(images.back().size());
    }
    const Packing packing = pack(sizes, horizontally);
    QImage picture = emptyPicture(packing, format);
    picture.fill(background);
    QPainter painter(&picture);
    for (size_t at = 0; at < images.size(); ++at)
        painter.drawImage(int(packing.places[at].first), int(packing.places[at].second), images[at]);
    return picture;
}

}  // namespace

QStringList combineSheets(const QStringList &sheets, const FieldValues &program, const QString &background, const QString &folderName,
                          const StopSignal &signal)
{
    const std::vector<qint64> groups = packs(sheets.size(), packSize(program.text("combine_pack"_L1)));
    const NamingRules rules = namingRules(program);
    QStringList saved;
    qsizetype from = 0;
    for (size_t at = 0; at < groups.size(); ++at) {
        const QImage picture = combined(sheets.sliced(from, groups[at]), program.flag("combine_horizontally"_L1), rules.extension, QColor(background), signal);
        from += groups[at];
        const QString base = combinedBase(folderName, groups.size() > 1 ? int(at) + 1 : 0);
        HeldName name = HeldName::take(paths::folderOf(sheets.first()), base, rules);
        savePicture(picture, name.path(), program);
        name.setSaved();
        saved.append(name.path());
    }
    return saved;
}

}  // namespace thumbnails
