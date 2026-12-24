// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "chrono/look/theme.h"
#include "chrono/updates/c_update_check.h"

#include <QStringList>

#include <optional>
#include <vector>

// --- Version ------------------------------------------------------------
// application_setup.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// What Qt is given: the program's own arguments and -nograb, so no open list or menu takes the keyboard of the desktop.
// It ends with a null pointer, as argv does
std::vector<char *> argumentsForQt(int argc, char *argv[]);
// The arguments the program was started with, without what was added for Qt
QStringList ownArguments(int argc, char *argv[]);
// --dark or --light: the theme of this run only; the last one counts
std::optional<chrono::Theme> themeAsked(const QStringList &arguments);

// The names, the look and the fonts of the program, before its first window
void setUpApplication();

// The languages of the computer, the most wanted first. On Windows the one the setup found comes before them
QStringList computerLanguages(const QString &programFolder);

// The theme of the word the settings keep: light, dark or system
chrono::Theme themeOf(const QString &word);
QString wordOf(chrono::Theme theme);
// How often to look for an update, by its word in settings.json: the library calls "off" of the settings "never"
CUpdateCheck::HowOften howOftenOf(const QString &word);
QString wordOf(CUpdateCheck::HowOften often);

}  // namespace thumbnails
