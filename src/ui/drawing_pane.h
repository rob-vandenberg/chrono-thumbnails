// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/profile.h"

#include <QWidget>

// --- Version ------------------------------------------------------------
// drawing_pane.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class QComboBox;
class QLabel;
class QPushButton;
class QTimeEdit;

namespace thumbnails {

class SheetSketch;

// The length and shape of a sample video, the sheet drawn for it at once, one line on the result, and [Preview] for the real
// sheet of a real video (D-029)
class DrawingPane : public QWidget {
    Q_OBJECT

public:
    DrawingPane(int seconds, const QString &shape, QWidget *parent = nullptr);

    int seconds() const;
    QString shape() const;
    void allowPreview(bool allowed);
    // How far the preview is, or why it could not be made
    void showProgress(const QString &text);
    // What keeps the drawing from being made is said in its place; no profile shows nothing
    void draw(const Profile *profile, bool withTimes);

signals:
    void sampleChanged();
    void previewAsked();

private:
    QTimeEdit *m_length;
    QComboBox *m_shape;
    SheetSketch *m_sketch;
    QLabel *m_summary;
    QPushButton *m_preview;
    QLabel *m_progress;
};

}  // namespace thumbnails
