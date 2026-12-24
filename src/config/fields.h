// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QString>

#include <variant>
#include <vector>

// --- Version ------------------------------------------------------------
// fields.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Every field of a profile and of the program (D-007, D-029): its key in the file, its page and group in the Settings window,
// its kind and its default. The Settings window is built from this list. No field has a limit of the program's own.
namespace thumbnails {

using FieldValue = std::variant<bool, int, double, QString>;

enum class Kind { Yes, Whole, Number, Text, Choice, Colour, Font, Path };

// How the Settings window shows a field, where its kind alone does not say it
enum class Style { Usual, Radio, RadioDown, Menu, Extensions, Template, Picture, Preset, Slider };

struct Choice {
    const char *value;  // in the file; it never changes with a word
    const char *shown;  // not translated yet
};

struct Field {
    const char *key = "";
    const char *page = "";
    const char *group = "";
    const char *label = "";
    Kind kind = Kind::Text;
    FieldValue standard = QString();
    std::vector<Choice> choices = {};  // a yes or no with two answers holds "off" and "on"
    const char *hover = "";
    Style style = Style::Usual;
    bool shown = true;                // false for the size and bold of a font: its button sets them
    std::vector<const char *> parts = {};  // for a font: the keys of its size and its bold
    bool program = false;             // a setting of the program, the same for every profile
    const char *called = "";          // the name a message uses, where the words on screen are none
    const char *after = "";           // words after the box

    QString keyText() const { return QString::fromLatin1(key); }
    // The name a message uses, in the language in use
    QString name() const;
    // The default; that of the language is the computer's, when the program has it
    FieldValue defaultValue() const;
};

const std::vector<Field> &allFields();
// The field with this key, or nothing
const Field *fieldOf(const QString &key);
// The pages of the Settings window, in their order
const std::vector<const char *> &profilePages();

// The longest times one sheet may take, in seconds
const std::vector<Choice> &timeouts();
// Every language of the program, each named as it calls itself
const std::vector<Choice> &languageChoices();
// The language of the program for the first of these names (nl-NL, pt-BR) it has; US English when it has none
QString matchingLanguage(const QStringList &names);
QString defaultLanguage();
void setDefaultLanguage(const QString &code);

// Whether a corner choice is at the top, and whether it is at the right
bool isAtTop(const QString &corner);
bool isAtRight(const QString &corner);

}  // namespace thumbnails
