// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QString>

#include <functional>

// --- Version ------------------------------------------------------------
// language_switch.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class QWidget;

namespace thumbnails {

// Puts this language in use: the program's texts, the library's and Qt's own. Every open window shows its texts again
void showLanguage(const QString &code);
QString shownLanguage();

// Sets the texts now and after every change of language, for as long as the owner lives
void showTranslated(QWidget *owner, std::function<void()> setTexts);

}  // namespace thumbnails
