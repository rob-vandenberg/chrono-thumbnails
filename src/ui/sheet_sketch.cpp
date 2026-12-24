// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/sheet_sketch.h"

#include "chrono/look/colour_table.h"
#include "chrono/look/program_scale.h"
#include "chrono/look/window_colours.h"
#include "drawing/sheet.h"

#include <QPainter>

#include <cmath>

// --- Version ------------------------------------------------------------
// sheet_sketch.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using chrono::scaledSize;

namespace thumbnails {

QString shortClock(double seconds)
{
    const qint64 whole = std::max<qint64>(0, qint64(std::nearbyint(seconds)));
    const auto two = [](qint64 number) { return QString::number(number).rightJustified(2, u'0'); };
    const qint64 hours = whole / 3600;
    const qint64 minutes = whole % 3600 / 60;
    return hours ? QString::number(hours) + u':' + two(minutes) + u':' + two(whole % 60) : QString::number(minutes) + u':' + two(whole % 60);
}

SheetSketch::SheetSketch(QWidget *parent) : QWidget(parent)
{
    QSizePolicy policy(QSizePolicy::Expanding, QSizePolicy::Preferred);
    policy.setHeightForWidth(true);
    setSizePolicy(policy);
}

void SheetSketch::showPlan(std::optional<SheetPlan> plan, bool withTimes)
{
    m_plan = std::move(plan);
    m_withTimes = withTimes;
    updateGeometry();
    update();
}

int SheetSketch::heightForWidth(int width) const
{
    constexpr int LeastHeight = 60;
    double shape = 9.0 / 16;
    if (m_plan) {
        const SheetLayout &layout = m_plan->sheets.front().layout;
        const auto [sheetWidth, sheetHeight] = sheetSize(layout.grid, layout.rules);
        if (sheetWidth > 0)
            shape = double(sheetHeight) / double(sheetWidth);
    }
    return std::max(scaledSize(LeastHeight), int(std::min(width * shape, 2.0 * width)));
}

QSize SheetSketch::sizeHint() const
{
    return {scaledSize(320), scaledSize(240)};
}

void SheetSketch::paintEvent(QPaintEvent *)
{
    if (!m_plan)
        return;
    const Profile &profile = m_plan->profile;
    const PlannedSheet &sheet = m_plan->sheets.front();
    const auto [sheetWidth, sheetHeight] = sheetSize(sheet.layout.grid, sheet.layout.rules);
    if (sheetWidth < 1 || sheetHeight < 1)
        return;
    QPainter painter(this);
    painter.setRenderHint(QPainter::Antialiasing);
    const double scale = std::min(double(width()) / double(sheetWidth), double(height()) / double(sheetHeight));
    painter.scale(scale, scale);
    painter.fillRect(QRectF(0, 0, double(sheetWidth), double(sheetHeight)), QColor(profile.text("background_colour"_L1)));
    drawHeader(painter, double(sheetWidth), double(sheetHeight));

    const double top = gridTop(sheet.layout, profile);
    const double margin = double(sheet.layout.rules.margin);
    const auto &colours = chrono::coloursOf(this);
    const QString program = u"chrono-thumbnails"_s;
    const QColor tileColour = colours.colour(program, u"sample_tile"_s);
    const QColor textColour = colours.colour(program, u"sample_mark_text"_s);
    QFont numberFont = font();
    const std::vector<Place> places = sheet.layout.places();
    for (size_t at = 0; at < places.size(); ++at) {
        const Place &place = places[at];
        const QRectF tile(margin + double(place.left), top + double(place.top), double(place.width), double(place.height));
        const auto found = std::find(sheet.order.begin(), sheet.order.end(), int(at));
        const size_t number = size_t(found - sheet.order.begin());
        const bool isFilled = number < sheet.positions.size();
        painter.fillRect(tile, isFilled ? tileColour : tileColour.darker(160));
        if (profile.flag("outline_on"_L1)) {
            painter.setBrush(Qt::NoBrush);
            painter.setPen(QPen(QColor(profile.text("outline_colour"_L1)), std::max(1, profile.whole("outline_px"_L1))));
            painter.drawRect(tile);
        }
        if (!isFilled)
            continue;
        if (profile.flag("time_on"_L1))
            drawTimeMark(painter, tile);
        QString text = QString::number(number + 1);
        if (m_withTimes)
            text += u'\n' + shortClock(sheet.positions[number]);
        numberFont.setPixelSize(std::max(1, int(std::min(tile.height() / (m_withTimes ? 3.2 : 2.2), tile.width() / 3))));
        painter.setFont(numberFont);
        painter.setPen(textColour);
        painter.drawText(tile, Qt::AlignCenter, text);
    }
}

void SheetSketch::drawHeader(QPainter &painter, double width, double height) const
{
    const SheetLayout &layout = m_plan->sheets.front().layout;
    if (layout.lines.isEmpty())
        return;
    const Profile &profile = m_plan->profile;
    painter.setFont(headerFont(profile));
    painter.setPen(QColor(profile.text("header_colour"_L1)));
    const double margin = double(layout.rules.margin);
    const double band = double(layout.rules.headerHeight) - std::max(0, profile.whole("margin"_L1));
    const QString position = profile.text("header_position"_L1);
    const double top = isAtTop(position) ? margin : height - margin - band;
    const Qt::Alignment side = isAtRight(position) ? Qt::AlignRight : Qt::AlignLeft;
    painter.drawText(QRectF(margin, top, width - 2 * margin, band), int(side | Qt::AlignTop), layout.lines.join(u'\n'));
}

// A small bar in the colour of the time, in the corner where the time stands
void SheetSketch::drawTimeMark(QPainter &painter, const QRectF &tile) const
{
    const QString corner = m_plan->profile.text("time_corner"_L1);
    const double width = tile.width() * 0.3;
    const double height = std::max(1.0, tile.height() * 0.1);
    const double left = isAtRight(corner) ? tile.right() - width - tile.width() * 0.04 : tile.left() + tile.width() * 0.04;
    const double top = isAtTop(corner) ? tile.top() + tile.height() * 0.04 : tile.bottom() - height - tile.height() * 0.04;
    painter.fillRect(QRectF(left, top, width, height), QColor(m_plan->profile.text("time_colour"_L1)));
}

}  // namespace thumbnails
