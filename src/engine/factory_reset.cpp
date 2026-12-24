// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/factory_reset.h"

#include "config/settings_folder.h"
#include "core/paths.h"

#include <QDir>

// --- Version ------------------------------------------------------------
// factory_reset.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

void deleteAllSettings(const QString &folder)
{
    if (paths::nameOf(folder) != QLatin1StringView(SettingsFolderName))
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "not the settings folder of Chrono Thumbnails")));
    QDir(folder).removeRecursively();  // skips what it cannot delete
}

}  // namespace thumbnails
