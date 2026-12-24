// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "chrono/dialog/c_dialog_window.h"

#include <QHash>

// --- Version ------------------------------------------------------------
// extensions_window.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class QCheckBox;

namespace thumbnails {

// Video Extensions (D-017): a tick box per extension the program knows
class ExtensionsWindow : public CDialogWindow {
    Q_OBJECT

public:
    ExtensionsWindow(const QString &chosen, QWidget *parent);
    // The ticked ones as the setting keeps them; none ticked means every one
    QString text() const;

private:
    QHash<QString, QCheckBox *> m_boxes;
};

}  // namespace thumbnails
