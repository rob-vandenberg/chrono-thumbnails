// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/window_settings.h"

#include "chrono/look/window_place.h"
#include "config/settings_folder.h"
#include "core/paths.h"

#include <QDateTime>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QPoint>
#include <QSizeF>
#include <QWidget>

// --- Version ------------------------------------------------------------
// window_settings.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

// "x,y,width,height", the size at 100 %, and ",maximized" behind it
void takeOverPlace(QSettings &windows, const QString &key, const QString &place)
{
    const QStringList parts = place.split(u',');
    const bool maximized = parts.size() == 5 && parts[4] == "maximized"_L1;
    if (parts.size() != 4 && !maximized)
        return;
    int numbers[4] = {};
    for (qsizetype at = 0; at < 4; ++at) {
        bool isNumber = false;
        numbers[at] = parts[at].toInt(&isNumber);
        if (!isNumber)
            return;
    }
    if (numbers[2] <= 0 || numbers[3] <= 0)
        return;
    windows.setValue(key + "-position"_L1, QPoint(numbers[0], numbers[1]));
    windows.setValue(key + "-size"_L1, QSizeF(numbers[2], numbers[3]));
    windows.setValue(key + "-maximized"_L1, maximized);
}

void takeOverUpdates(QSettings &windows)
{
    QFile file(paths::joined(settingsFolder(), u"updates.json"_s));
    if (!file.open(QIODevice::ReadOnly))
        return;
    const QJsonObject kept = QJsonDocument::fromJson(file.readAll()).object();
    const double checked = kept.value("checked_at"_L1).toDouble();
    if (checked > 0)
        windows.setValue(u"update/when_the_last_check_was_answered"_s, QDateTime::fromSecsSinceEpoch(qint64(checked)).toString(Qt::ISODate));
    if (const QString skipped = kept.value("skipped"_L1).toString(); !skipped.isEmpty())
        windows.setValue(u"update/the_skipped_version"_s, skipped);
}

QByteArray geometryOf(const QString &text)
{
    return QByteArray::fromBase64(text.toLatin1());
}

}  // namespace

std::unique_ptr<QSettings> openWindowSettings(const Settings &settings)
{
    auto windows = std::make_unique<QSettings>(paths::joined(settingsFolder(), u"windows.ini"_s), QSettings::IniFormat);
    const QString taken = u"python-version-taken-over"_s;
    if (windows->contains(taken))
        return windows;
    windows->setValue(taken, true);
    for (auto it = settings.windowPlaces.begin(); it != settings.windowPlaces.end(); ++it)
        takeOverPlace(*windows, it.key(), it.value());
    windows->setValue(u"old/settings_window"_s, geometryOf(settings.windowPlaces.value(u"settings_window"_s)));
    windows->setValue(u"old/main_window"_s, geometryOf(settings.unknown.value("main_window_geometry"_L1).toString()));
    windows->setValue(u"drawing-open"_s, settings.sketchOpen);
    takeOverUpdates(*windows);
    return windows;
}

void takeOverOldPlace(QWidget *window, QSettings &windows, const QString &oldKey, const QString &key)
{
    chrono::takeOverGeometry(window, windows, oldKey, key);
}

}  // namespace thumbnails
