// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "chrono/dialog/c_dialog_window.h"
#include "core/auto_grid.h"

#include <QImage>

// --- Version ------------------------------------------------------------
// preview_window.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class QSettings;

namespace thumbnails {

struct PreviewedSheet {
    QImage image;
    Grid grid;
};

// The real sheet of one video, made with the settings as they stand
class PreviewWindow : public CDialogWindow {
    Q_OBJECT

public:
    PreviewWindow(const PreviewedSheet &sheet, const QString &video, QSettings &windows, QWidget *parent);
};

}  // namespace thumbnails
