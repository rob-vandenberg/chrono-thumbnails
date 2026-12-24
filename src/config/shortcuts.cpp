// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/shortcuts.h"

#include <QCoreApplication>
#include <QJsonArray>
#include <QJsonObject>

// --- Version ------------------------------------------------------------
// shortcuts.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

const std::vector<Action> &allActions()
{
    static const std::vector<Action> actions = {
        {"add_files", QT_TRANSLATE_NOOP("ChronoThumbnails", "Add files"), ActionWindow::Main, {u"Ins"_s}},
        {"add_folders", QT_TRANSLATE_NOOP("ChronoThumbnails", "Add folders"), ActionWindow::Main, {u"Shift+Ins"_s}},
        {"remove", QT_TRANSLATE_NOOP("ChronoThumbnails", "Remove"), ActionWindow::Main, {u"Del"_s}},
        {"clear", QT_TRANSLATE_NOOP("ChronoThumbnails", "Clear the list"), ActionWindow::Main, {u"Ctrl+Del"_s}},
        {"start", QT_TRANSLATE_NOOP("ChronoThumbnails", "Start"), ActionWindow::Main, {u"Ctrl+Return"_s, u"Ctrl+Enter"_s}},
        {"settings", QT_TRANSLATE_NOOP("ChronoThumbnails", "Preferences"), ActionWindow::Main, {u"Ctrl+S"_s}},
        {"about", QT_TRANSLATE_NOOP("ChronoThumbnails", "About"), ActionWindow::Main, {u"F1"_s}},
        {"drawing", QT_TRANSLATE_NOOP("ChronoThumbnails", "Show or hide the drawing"), ActionWindow::Settings, {u"Ctrl+B"_s}},
        {"previous_section", QT_TRANSLATE_NOOP("ChronoThumbnails", "Previous section"), ActionWindow::Settings, {u"PgUp"_s}},
        {"next_section", QT_TRANSLATE_NOOP("ChronoThumbnails", "Next section"), ActionWindow::Settings, {u"PgDown"_s}},
    };
    return actions;
}

bool isReservedKey(const QString &key)
{
    static const QStringList reserved{u"Esc"_s, u"Tab"_s, u"Shift+Tab"_s, u"Return"_s, u"Enter"_s,
                                      u"Space"_s, u"Left"_s, u"Right"_s, u"Up"_s, u"Down"_s};
    return reserved.contains(key);
}

Shortcuts defaultShortcuts()
{
    Shortcuts shortcuts;
    for (const Action &action : allActions())
        shortcuts.insert(QString::fromLatin1(action.key), action.keys);
    return shortcuts;
}

Shortcuts checkedShortcuts(const QJsonValue &stored)
{
    constexpr qsizetype MostKeys = 20;  // more is damage in the file, not keys a person added
    Shortcuts shortcuts = defaultShortcuts();
    for (auto it = shortcuts.begin(); it != shortcuts.end(); ++it) {
        const QJsonValue keys = stored.toObject().value(it.key());
        if (!keys.isArray())
            continue;
        it->clear();
        for (qsizetype at = 0; at < std::min(keys.toArray().size(), MostKeys); ++at) {
            const QString key = keys[at].toString();
            if (!key.isEmpty() && !isReservedKey(key) && !it->contains(key))
                it->append(key);
        }
    }
    return shortcuts;
}

}  // namespace thumbnails
