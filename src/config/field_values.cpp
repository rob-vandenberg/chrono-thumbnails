// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/field_values.h"

#include "core/texts.h"

#include <QRegularExpression>

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

// --- Version ------------------------------------------------------------
// field_values.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

std::optional<FieldValue> checkedValue(const Field &field, const QJsonValue &value)
{
    static const QRegularExpression colour(u"^#[0-9a-fA-F]{6}$"_s);
    switch (field.kind) {
    case Kind::Yes:
        if (value.isBool())
            return value.toBool();
        return {};
    case Kind::Whole: {
        const double number = value.toDouble(0.5);
        if (value.isDouble() && number == std::floor(number) && std::abs(number) <= std::numeric_limits<int>::max())
            return int(number);
        return {};
    }
    case Kind::Number:
        if (value.isDouble() && std::isfinite(value.toDouble()))
            return value.toDouble();
        return {};
    case Kind::Choice:
        if (value.isString() && std::ranges::any_of(field.choices, [&](const Choice &one) { return value.toString() == QLatin1StringView(one.value); }))
            return value.toString();
        return {};
    case Kind::Colour:
        if (value.isString() && colour.match(value.toString()).hasMatch())
            return value.toString().toLower();
        return {};
    case Kind::Text:
    case Kind::Font:
    case Kind::Path:
        if (value.isString())
            return value.toString();
        return {};
    }
    return {};
}

QJsonValue jsonOf(const FieldValue &value)
{
    return std::visit([](const auto &held) { return QJsonValue(held); }, value);
}

FieldValues::FieldValues(Of of)
{
    for (const Field &field : allFields()) {
        if (field.program == (of == Of::Program))
            m_values.insert(field.keyText(), field.defaultValue());
    }
}

const FieldValue &FieldValues::value(QLatin1StringView key) const
{
    const auto found = m_values.constFind(QString(key));
    if (found == m_values.constEnd())
        throw std::logic_error("no field here: " + std::string(key.data(), size_t(key.size())));
    return *found;
}

double FieldValues::number(QLatin1StringView key) const
{
    const FieldValue &found = value(key);
    const int *whole = std::get_if<int>(&found);
    return whole ? *whole : std::get<double>(found);
}

void FieldValues::set(const QString &key, const QJsonValue &value)
{
    if (!m_values.contains(key))
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{key} is no field here"), {{"key", key}}));
    const std::optional<FieldValue> good = checkedValue(*fieldOf(key), value);
    if (!good)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{value!r} does not fit the field {key}"),
                                    {{"value!r", value.toVariant().toString()}, {"key", key}}));
    m_values[key] = *good;
}

QJsonObject FieldValues::toJson() const
{
    QJsonObject object;
    for (auto it = m_values.cbegin(); it != m_values.cend(); ++it)
        object.insert(it.key(), jsonOf(it.value()));
    return object;
}

}  // namespace thumbnails
