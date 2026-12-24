// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QString>

#include <initializer_list>
#include <stdexcept>
#include <utility>

// --- Version ------------------------------------------------------------
// texts.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The texts a person sees, in the language in use. Every text stands in the catalogue under one context, and is marked for
// it in US English with QT_TRANSLATE_NOOP("ChronoThumbnails", "...").
namespace thumbnails {

using Named = std::initializer_list<std::pair<const char *, QString>>;

QString translated(const char *text);
// The text with every {name} replaced by its value, in one pass: a value that holds a {name} itself stays as it is
QString translated(const char *text, Named values);
// The form of the text for this number; {count} is the number. The catalogue knows the text by its form for many, marked
// with QT_TRANSLATE_N_NOOP; the form for one is what US English shows for 1.
QString translatedCount(const char *one, const char *many, int count);
QString filled(const QString &text, Named values);
// A number as the messages show it: 5.0, 0.25
QString shownNumber(double number);

// A value or a file that cannot be used: the message is written for the person
class PersonError : public std::runtime_error {
public:
    explicit PersonError(const QString &message);
    const QString &message() const { return m_message; }

private:
    QString m_message;
};

class ValueError : public PersonError { using PersonError::PersonError; };
class GridError : public PersonError { using PersonError::PersonError; };
class VideoInfoError : public PersonError { using PersonError::PersonError; };

}  // namespace thumbnails
