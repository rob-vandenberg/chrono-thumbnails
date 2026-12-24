// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/fields.h"

#include "core/texts.h"

#include <QHash>
#include <QStringList>

// --- Version ------------------------------------------------------------
// fields.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

QString &standardLanguage()
{
    static QString code = u"en_US"_s;
    return code;
}

}  // namespace

QString Field::name() const
{
    return translated(*called ? called : label);
}

FieldValue Field::defaultValue() const
{
    return keyText() == "language"_L1 ? FieldValue(defaultLanguage()) : standard;
}

const Field *fieldOf(const QString &key)
{
    static const QHash<QString, const Field *> known = [] {
        QHash<QString, const Field *> found;
        for (const Field &field : allFields())
            found.insert(field.keyText(), &field);
        return found;
    }();
    return known.value(key);
}

const std::vector<const char *> &profilePages()
{
    static const std::vector<const char *> pages = {"Layout", "Moments", "Tiles", "Header", "Background"};
    return pages;
}

QString matchingLanguage(const QStringList &names)
{
    const auto first = [](const auto &fits) -> QString {
        for (const Choice &language : languageChoices()) {
            const QString code = QString::fromLatin1(language.value);
            if (fits(code))
                return code;
        }
        return {};
    };
    for (const QString &name : names) {
        const QString wanted = name.trimmed().replace(u'-', u'_');
        const QString alone = wanted.section(u'_', 0, 0).toLower();
        if (alone.isEmpty())
            continue;
        QString found = first([&](const QString &code) { return code.compare(wanted, Qt::CaseInsensitive) == 0; });
        if (found.isEmpty())
            found = first([&](const QString &code) { return code == alone; });
        if (found.isEmpty() && alone == "en"_L1)
            found = u"en_US"_s;
        if (found.isEmpty())
            found = first([&](const QString &code) { return code.section(u'_', 0, 0) == alone; });
        if (!found.isEmpty())
            return found;
    }
    return u"en_US"_s;
}

QString defaultLanguage()
{
    return standardLanguage();
}

void setDefaultLanguage(const QString &code)
{
    standardLanguage() = matchingLanguage({code});
}

bool isAtTop(const QString &corner)
{
    return corner.startsWith("top"_L1);
}

bool isAtRight(const QString &corner)
{
    return corner.endsWith("right"_L1);
}

}  // namespace thumbnails
