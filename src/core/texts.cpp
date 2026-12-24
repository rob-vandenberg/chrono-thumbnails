// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/texts.h"

#include <QCoreApplication>
#include <QLocale>

#include <cmath>

// --- Version ------------------------------------------------------------
// texts.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

namespace {
constexpr char Context[] = "ChronoThumbnails";
}

QString filled(const QString &text, Named values)
{
    QString result;
    qsizetype from = 0;
    while (from < text.size()) {
        const qsizetype open = text.indexOf(u'{', from);
        const qsizetype close = open < 0 ? -1 : text.indexOf(u'}', open);
        if (close < 0)
            break;
        const QStringView name = QStringView(text).mid(open + 1, close - open - 1);
        const QString *value = nullptr;
        for (const auto &[key, shown] : values) {
            if (name == QLatin1StringView(key))
                value = &shown;
        }
        result += QStringView(text).mid(from, open - from);
        if (value)
            result += *value;
        else
            result += QStringView(text).mid(open, close - open + 1);
        from = close + 1;
    }
    return result + QStringView(text).mid(from);
}

QString translated(const char *text)
{
    return QCoreApplication::translate(Context, text);
}

QString translated(const char *text, Named values)
{
    return filled(translated(text), values);
}

QString translatedCount(const char *one, const char *many, int count)
{
    QString form = QCoreApplication::translate(Context, many, nullptr, count);
    if (count == 1 && form == QString::fromUtf8(many))
        form = QString::fromUtf8(one);
    return filled(form, {{"count", QString::number(count)}});
}

QString shownNumber(double number)
{
    const QString text = QString::number(number, 'g', QLocale::FloatingPointShortest);
    return std::isfinite(number) && number == std::floor(number) && !text.contains(u'e') ? text + ".0" : text;
}

PersonError::PersonError(const QString &message) : std::runtime_error(message.toStdString()), m_message(message) {}

}  // namespace thumbnails
