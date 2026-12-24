// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QLabel>
#include <QPlainTextEdit>
#include <QPushButton>
#include <QSpinBox>

#include <functional>

// --- Version ------------------------------------------------------------
// small_widgets.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class QGridLayout;

namespace thumbnails {

// The font of a layout's picture and of the header text: every character as wide, so what lines up here lines up on the sheet
QFont fixedFont();
// A round button or tick box exactly one line of text high, so the room between two of them is as drawn
void makeOneLineHigh(QWidget *button);

// A button that is painted in the colour it holds
class ColourButton : public QPushButton {
    Q_OBJECT

public:
    explicit ColourButton(QWidget *parent = nullptr);
    void setColour(const QString &colour);

signals:
    void chosen(const QString &colour);

protected:
    void changeEvent(QEvent *event) override;

private:
    void fit();
    void paint();

    QString m_colour;
};

// The header text box: it asks for the height its lines need, and gives way down to two lines when the page has less room
class LinesBox : public QPlainTextEdit {
    Q_OBJECT

public:
    explicit LinesBox(QWidget *parent = nullptr);
    void fitLines();
    QSize sizeHint() const override;
    QSize minimumSizeHint() const override;

private:
    // The height that holds so many lines without a scroll bar, for two lines or more
    int roomFor(int lines) const;

    int m_wanted = 0;
};

// A text that wraps with its width and is as high as its lines at that width
class WrappingLabel : public QLabel {
    Q_OBJECT

public:
    explicit WrappingLabel(const QString &text, QWidget *parent = nullptr);
    bool hasHeightForWidth() const override { return false; }
    QSize sizeHint() const override;

protected:
    void resizeEvent(QResizeEvent *event) override;
};

// The box of a Mosaic layout of the person's own, as high as a 16:9 picture of its width
class LayoutBox : public QPlainTextEdit {
    Q_OBJECT

public:
    explicit LayoutBox(QWidget *parent = nullptr);
    QSize sizeHint() const override;
    QSize minimumSizeHint() const override;

protected:
    void resizeEvent(QResizeEvent *event) override;

private:
    int highOf() const;
};

// A label with its answers one under the other: right behind it, or on the lines below it when the line has no room
class AnswersOfLabel : public QWidget {
    Q_OBJECT

public:
    AnswersOfLabel(QLabel *label, QWidget *answers);
    int widthBeside() const;
    void put(bool below);

private:
    QLabel *m_label;
    QWidget *m_answers;
    QGridLayout *m_grid;
};

// A number box narrower than Qt makes it
class NarrowSpinBox : public QSpinBox {
    Q_OBJECT

public:
    using QSpinBox::QSpinBox;
    QSize sizeHint() const override;
    QSize minimumSizeHint() const override;
};

}  // namespace thumbnails
