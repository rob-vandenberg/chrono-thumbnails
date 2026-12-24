// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg
//
// This program is free software: you can redistribute it and/or modify it
// under the terms of the GNU Affero General Public License version 3 as
// published by the Free Software Foundation.
//
// This program is distributed in the hope that it will be useful, but
// WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Affero
// General Public License for more details.
//
// You should have received a copy of the GNU Affero General Public License
// along with this program. If not, see <https://www.gnu.org/licenses/>.

// Makes the icon of the Windows program from art/chrono-thumbnails.svg, at every build: windows_icon PICTURE.svg ICON.ico

#include <QBuffer>
#include <QByteArray>
#include <QDataStream>
#include <QFile>
#include <QGuiApplication>
#include <QImage>
#include <QList>
#include <QPainter>
#include <QSvgRenderer>

#include <cstdio>

// --- Version ------------------------------------------------------------
// windows_icon.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release

namespace {

constexpr int largest = 256;  // pixels: kept as PNG, the others as the bitmaps that every program can read
constexpr int bitsPerPixel = 32;

QImage pictureOf(QSvgRenderer &art, int size)
{
    QImage image(size, size, QImage::Format_ARGB32_Premultiplied);
    image.fill(Qt::transparent);
    QPainter painter(&image);
    art.render(&painter, QRectF(0, 0, size, size));
    painter.end();
    return image.convertToFormat(QImage::Format_ARGB32);
}

QByteArray asPng(const QImage &image)
{
    QByteArray bytes;
    QBuffer buffer(&bytes);
    buffer.open(QIODevice::WriteOnly);
    image.save(&buffer, "PNG");
    return bytes;
}

// The bitmap of an icon: its header with twice the height, the rows from the lowest up, then a mask that hides nothing.
QByteArray asBitmap(const QImage &image)
{
    QByteArray bytes;
    QDataStream out(&bytes, QIODevice::WriteOnly);
    out.setByteOrder(QDataStream::LittleEndian);
    constexpr quint32 headerSize = 40;
    const int size = image.width();
    out << headerSize << qint32(size) << qint32(2 * size) << quint16(1) << quint16(bitsPerPixel);
    for (int rest = 0; rest < 6; ++rest)  // no compression, and nothing said about sizes and colours
        out << quint32(0);
    for (int row = size - 1; row >= 0; --row)
        out.writeRawData(reinterpret_cast<const char *>(image.constScanLine(row)), size * 4);
    const QByteArray mask((size + 31) / 32 * 4 * size, '\0');
    out.writeRawData(mask.constData(), static_cast<int>(mask.size()));
    return bytes;
}

} // namespace

int main(int argc, char *argv[])
{
    qputenv("QT_QPA_PLATFORM", "offscreen");
    const QGuiApplication application(argc, argv);
    const QStringList arguments = QCoreApplication::arguments();
    if (arguments.size() != 3)
        return 1;
    QSvgRenderer art(arguments[1]);
    if (!art.isValid()) {
        std::fprintf(stderr, "%s can't be read\n", qPrintable(arguments[1]));
        return 1;
    }
    const QList<int> sizes{16, 20, 24, 32, 40, 48, 64, 96, 128, largest};
    QList<QByteArray> pictures;
    for (const int size : sizes) {
        const QImage image = pictureOf(art, size);
        pictures += size == largest ? asPng(image) : asBitmap(image);
    }
    QFile file(arguments[2]);
    if (!file.open(QIODevice::WriteOnly))
        return 1;
    QDataStream out(&file);
    out.setByteOrder(QDataStream::LittleEndian);
    out << quint16(0) << quint16(1) << quint16(sizes.size());
    constexpr int headerSize = 6;
    constexpr int entrySize = 16;
    quint32 place = static_cast<quint32>(headerSize + entrySize * sizes.size());
    for (qsizetype index = 0; index < sizes.size(); ++index) {
        const auto side = static_cast<quint8>(sizes[index] % largest);  // 0 is 256
        out << side << side << quint8(0) << quint8(0) << quint16(1) << quint16(bitsPerPixel) << static_cast<quint32>(pictures[index].size()) << place;
        place += static_cast<quint32>(pictures[index].size());
    }
    for (const QByteArray &picture : pictures)
        out.writeRawData(picture.constData(), static_cast<int>(picture.size()));
    return file.flush() ? 0 : 1;
}
