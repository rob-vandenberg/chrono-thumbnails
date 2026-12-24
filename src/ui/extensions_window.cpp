// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/extensions_window.h"

#include "core/texts.h"
#include "core/video_names.h"

#include <QCheckBox>
#include <QGridLayout>
#include <QLabel>

// --- Version ------------------------------------------------------------
// extensions_window.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

ExtensionsWindow::ExtensionsWindow(const QString &chosen, QWidget *parent) : CDialogWindow(parent)
{
    constexpr int Columns = 6;
    setWindowTitle(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Video Extensions")));
    setBlocking(true);
    const QSet<QString> ticked = chosenExtensions(chosen);
    auto *rows = new QVBoxLayout;
    rows->addWidget(new QLabel(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Add files with the following extensions"))));
    auto *grid = new QGridLayout;
    int place = 0;
    for (const QString &extension : knownExtensions()) {
        auto *box = new QCheckBox(extension);
        box->setChecked(ticked.contains(extension));
        m_boxes.insert(extension, box);
        grid->addWidget(box, place / Columns, place % Columns);
        ++place;
    }
    rows->addLayout(grid);
    setContents(rows, {Ok, Cancel});
}

QString ExtensionsWindow::text() const
{
    QSet<QString> ticked;
    for (auto it = m_boxes.begin(); it != m_boxes.end(); ++it) {
        if (it.value()->isChecked())
            ticked.insert(it.key());
    }
    return extensionsText(ticked);
}

}  // namespace thumbnails
