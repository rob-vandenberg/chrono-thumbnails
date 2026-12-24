// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/list_icons.h"

#include "chrono/look/program_scale.h"

#include <QFile>
#include <QPainter>
#include <QPushButton>
#include <QStyleOptionProgressBar>
#include <QStylePainter>
#include <QSvgRenderer>

// --- Version ------------------------------------------------------------
// list_icons.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using chrono::scaledSize;

namespace thumbnails {

namespace {

QPixmap clearSquare(int size, double sharpness)
{
    const int dots = std::max(1, qRound(size * std::max(sharpness, 1.0)));
    QPixmap pixmap(dots, dots);
    pixmap.setDevicePixelRatio(double(dots) / size);
    pixmap.fill(Qt::transparent);
    return pixmap;
}

// Black or white, whichever is easier to read on this colour
QColor readableOn(const QColor &colour)
{
    return qGray(colour.rgb()) > 127 ? Qt::black : Qt::white;
}

// Half way to grey, for a theme whose switched-off windows keep the colour of a chosen row
QColor faded(const QColor &colour)
{
    const int grey = qGray(colour.rgb());
    return QColor((colour.red() + grey) / 2, (colour.green() + grey) / 2, (colour.blue() + grey) / 2);
}

}  // namespace

QIcon moveIcon(Move move, const QColor &colour, int size, double sharpness)
{
    QPixmap pixmap = clearSquare(size, sharpness);
    QPainter painter(&pixmap);
    painter.setRenderHint(QPainter::Antialiasing);
    painter.setPen(Qt::NoPen);
    painter.setBrush(colour);
    const int thick = std::max(2, size / 7);
    double top = 1;
    double bottom = size - 1;
    if (move == Move::ToTop) {
        painter.drawRect(1, 0, size - 2, thick);
        top = thick + 2;
    } else if (move == Move::ToBottom) {
        painter.drawRect(1, size - thick, size - 2, thick);
        bottom = size - thick - 2;
    }
    const bool isUpwards = move == Move::ToTop || move == Move::Up;
    const double point = isUpwards ? top : bottom;
    const double base = isUpwards ? bottom : top;
    painter.drawPolygon(QPolygonF{QPointF(size / 2.0, point), QPointF(size - 2, base), QPointF(2, base)});
    painter.end();
    return QIcon(pixmap);
}

QIcon cogwheelIcon(const QColor &colour, int size, double sharpness)
{
    QFile file(u":/icons/cogwheel.svg"_s);
    QByteArray picture = file.open(QIODevice::ReadOnly) ? file.readAll() : QByteArray();
    picture.replace("#000000", colour.name().toLatin1());  // the one colour of the file
    QSvgRenderer renderer(picture);
    QPixmap pixmap = clearSquare(size, sharpness);
    QPainter painter(&pixmap);
    painter.setRenderHint(QPainter::Antialiasing);
    renderer.render(&painter, QRectF(0, 0, size, size));
    painter.end();
    return QIcon(pixmap);
}

void paintSortButton(QPushButton *button)
{
    constexpr int Darker = 130;
    constexpr int Lighter = 115;
    const QPalette palette = button->window()->palette();
    const QColor face = palette.color(QPalette::Active, QPalette::Button);
    const QColor chosen = palette.color(QPalette::Active, QPalette::Highlight);
    const QColor offFace = palette.color(QPalette::Disabled, QPalette::Button);
    const QColor offOwn = palette.color(QPalette::Disabled, QPalette::Highlight);
    const QColor offChosen = offOwn != chosen ? offOwn : faded(chosen);
    const auto state = [](const QString &selector, const QColor &back, const QColor &text) {
        return u"QPushButton%1 { background-color: %2; color: %3; border-color: %4; }"_s.arg(selector, back.name(), text.name(), back.darker(Darker).name());
    };
    // Every state is named: a style sheet draws a button that is off as one that is on
    button->setStyleSheet(u"QPushButton { border: %1px solid; border-radius: %2px; padding: %3px %4px; }"_s.arg(scaledSize(1)).arg(scaledSize(3)).arg(scaledSize(2)).arg(scaledSize(8))
                          + state({}, face, palette.color(QPalette::Active, QPalette::ButtonText))
                          + u"QPushButton:hover { background-color: %1; }"_s.arg(face.lighter(Lighter).name())
                          + state(u":checked"_s, chosen, palette.color(QPalette::Active, QPalette::HighlightedText))
                          + state(u":disabled"_s, offFace, palette.color(QPalette::Disabled, QPalette::ButtonText))
                          + state(u":checked:disabled"_s, offChosen, readableOn(offChosen)));
}

void PlainProgressBar::paintEvent(QPaintEvent *)
{
    QStylePainter painter(this);
    QStyleOptionProgressBar option;
    initStyleOption(&option);
    option.textVisible = false;
    painter.drawControl(QStyle::CE_ProgressBar, option);
    if (!isTextVisible())
        return;
    painter.setPen(palette().color(QPalette::Text));
    painter.drawText(rect(), int(Qt::AlignCenter) | Qt::TextSingleLine, text());
}

}  // namespace thumbnails
