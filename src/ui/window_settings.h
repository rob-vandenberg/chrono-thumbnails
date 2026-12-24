// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/settings.h"

#include <QSettings>

#include <memory>

class QWidget;

// --- Version ------------------------------------------------------------
// window_settings.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// Where the windows stand, the drawing pane and the records of the update: windows.ini in the settings folder, so a factory
// reset takes it along. The first time it takes over what the Python version kept (settings.json and updates.json).
std::unique_ptr<QSettings> openWindowSettings(const Settings &settings);
// A place the Python version kept as Qt's own geometry; it takes over the size and place of this window once
void takeOverOldPlace(QWidget *window, QSettings &windows, const QString &oldKey, const QString &key);

}  // namespace thumbnails
