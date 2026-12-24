// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/preview_window.h"

#include "chrono/look/program_scale.h"
#include "core/texts.h"

#include <QLabel>
#include <QScrollArea>
#include <QVBoxLayout>

// --- Version ------------------------------------------------------------
// preview_window.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

PreviewWindow::PreviewWindow(const PreviewedSheet &sheet, const QString &video, QSettings &windows, QWidget *parent) : CDialogWindow(parent)
{
    constexpr QSize Largest(1600, 1000);
    constexpr QSize AroundPicture(40, 100);  // the scroll bar and the margins, the button and the title
    setAttribute(Qt::WA_DeleteOnClose);
    setWindowTitle(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Preview: {title}"), {{"title", video}}));
    const auto number = [](qint64 value) { return QString::number(value); };
    auto *picture = new QLabel;
    picture->setPixmap(QPixmap::fromImage(sheet.image));
    auto *scroll = new QScrollArea;
    scroll->setWidget(picture);
    auto *rows = new QVBoxLayout;
    rows->addWidget(new QLabel(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Grid {columns} x {rows}, thumbnails {thumbnail_width} x {thumbnail_height}, "
                                                                               "sheet {width} x {height} pixels"),
                                          {{"columns", number(sheet.grid.columns)},
                                           {"rows", number(sheet.grid.rows)},
                                           {"thumbnail_width", number(sheet.grid.thumbnailWidth)},
                                           {"thumbnail_height", number(sheet.grid.thumbnailHeight)},
                                           {"width", number(sheet.image.width())},
                                           {"height", number(sheet.image.height())}})));
    rows->addWidget(scroll, 1);
    setContents(rows, {Close});
    const QSize wanted = (QSizeF(sheet.image.size()) / (chrono::programScale() / 100.0)).toSize() + AroundPicture;
    keepPlace(windows, u"preview"_s, wanted.boundedTo(Largest));
}

}  // namespace thumbnails
