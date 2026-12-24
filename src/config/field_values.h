// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/fields.h"

#include <QHash>
#include <QJsonObject>
#include <QJsonValue>

#include <optional>

// --- Version ------------------------------------------------------------
// field_values.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// The value when it fits the kind of the field, else nothing
std::optional<FieldValue> checkedValue(const Field &field, const QJsonValue &value);
QJsonValue jsonOf(const FieldValue &value);

// The values of a profile, or of the program's settings, read back as the kind of their field. Every value was checked on its
// way in, so reading one as another kind is a fault of the program and throws.
class FieldValues {
public:
    enum class Of { Profile, Program };
    explicit FieldValues(Of of);

    bool contains(const QString &key) const { return m_values.contains(key); }
    const FieldValue &value(QLatin1StringView key) const;
    bool flag(QLatin1StringView key) const { return std::get<bool>(value(key)); }
    int whole(QLatin1StringView key) const { return std::get<int>(value(key)); }
    double number(QLatin1StringView key) const;
    const QString &text(QLatin1StringView key) const { return std::get<QString>(value(key)); }

    // Throws ValueError for a value that does not fit, or a key that is no field here
    void set(const QString &key, const QJsonValue &value);
    QJsonObject toJson() const;

    bool operator==(const FieldValues &) const = default;

private:
    QHash<QString, FieldValue> m_values;
};

}  // namespace thumbnails
