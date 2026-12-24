// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QHash>
#include <QJsonValue>
#include <QStringList>

#include <vector>

// --- Version ------------------------------------------------------------
// shortcuts.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The keyboard shortcuts (D-039): every action that can be given a key, and its keys by default. A key is kept in Qt's
// portable form ("Ctrl+B"), so the settings file reads the same on every computer and in every language.
namespace thumbnails {

enum class ActionWindow { Main, Settings };

struct Action {
    const char *key;   // its name in the settings file
    const char *name;  // in the list, not translated yet
    ActionWindow window;
    QStringList keys;  // by default
};

using Shortcuts = QHash<QString, QStringList>;  // by the key of the action

const std::vector<Action> &allActions();
// The keys that lists, fields and buttons need for themselves, and Esc
bool isReservedKey(const QString &key);
Shortcuts defaultShortcuts();
// What the settings file holds: an action it does not name has its keys by default, an unusable key is left out
Shortcuts checkedShortcuts(const QJsonValue &stored);

}  // namespace thumbnails
