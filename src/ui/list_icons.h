// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QIcon>
#include <QProgressBar>

// --- Version ------------------------------------------------------------
// list_icons.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class QPushButton;

namespace thumbnails {

// The signs of the buttons above the list, drawn by the program itself, so no font decides how they look (D-018). Each is drawn at
// the screen's own number of dots per point
enum class Move { ToTop, Up, Down, ToBottom };
QIcon moveIcon(Move move, const QColor &colour, int size, double sharpness);
QIcon cogwheelIcon(const QColor &colour, int size, double sharpness);

// One of the two sort buttons in the colours of the window; the sort in use has those of a chosen row
void paintSortButton(QPushButton *button);

// A progress bar with its text in the middle, in the colour of any text from 0 to 100 % (D-018)
class PlainProgressBar : public QProgressBar {
    Q_OBJECT

public:
    using QProgressBar::QProgressBar;

protected:
    void paintEvent(QPaintEvent *event) override;
};

}  // namespace thumbnails
