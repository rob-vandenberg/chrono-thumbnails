// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "drawing/sheet_plan.h"

#include <QWidget>

#include <optional>

// --- Version ------------------------------------------------------------
// sheet_sketch.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// 1:05, or 1:01:05 from an hour on
QString shortClock(double seconds);

// The sheet as the profile lays it out, scaled to its width: the background, the lines of the header, and every tile numbered in
// the order the frames fill them, with its time when that is asked for (D-029)
class SheetSketch : public QWidget {
    Q_OBJECT

public:
    explicit SheetSketch(QWidget *parent = nullptr);
    void showPlan(std::optional<SheetPlan> plan, bool withTimes);

    bool hasHeightForWidth() const override { return true; }
    int heightForWidth(int width) const override;
    QSize sizeHint() const override;

protected:
    void paintEvent(QPaintEvent *event) override;

private:
    void drawHeader(QPainter &painter, double width, double height) const;
    void drawTimeMark(QPainter &painter, const QRectF &tile) const;

    std::optional<SheetPlan> m_plan;
    bool m_withTimes = false;
};

}  // namespace thumbnails
