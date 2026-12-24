// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/settings.h"

#include "config/choices.h"
#include "config/settings_folder.h"

#include <QJsonArray>
#include <QJsonDocument>
#include <QThread>

#include <algorithm>
#include <cmath>

// --- Version ------------------------------------------------------------
// settings.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr qsizetype ItemColumns = 5;
constexpr int UnusableColumnWidth = 100'000;  // a stored width this large is damage in the file

// A whole number, or what stood there already
int whole(const QJsonValue &value, int standing)
{
    const double number = value.toDouble(0.5);
    return number == std::floor(number) && std::abs(number) <= std::numeric_limits<int>::max() ? int(number) : standing;
}

QList<int> columnWidths(const QJsonValue &stored)
{
    QList<int> widths;
    for (const QJsonValue &value : stored.toArray())
        widths.append(whole(value, 0));
    const bool usable = widths.size() == ItemColumns && std::ranges::all_of(widths, [](int width) { return width > 0 && width < UnusableColumnWidth; });
    return usable ? widths : QList<int>();
}

void readProgram(Settings &settings, const QJsonObject &data)
{
    const QJsonObject environment = data["environment"_L1].toObject();
    QJsonObject program = data["program"_L1].toObject();
    QJsonObject together = environment;  // where a part of them stood before version 2.0.100; "program" goes over it
    for (auto it = program.constBegin(); it != program.constEnd(); ++it)
        together.insert(it.key(), it.value());
    if (data["program"_L1].isObject()) {
        const QJsonObject choices = programChoices(together);
        for (auto it = choices.begin(); it != choices.end(); ++it)
            program.insert(it.key(), it.value());
    }
    const auto read = [&settings](const QJsonObject &stored, QJsonObject &unknown) {
        for (auto it = stored.constBegin(); it != stored.constEnd(); ++it) {
            const Field *field = fieldOf(it.key());
            if (!field)
                unknown.insert(it.key(), it.value());
            else if (field->program && checkedValue(*field, it.value()))
                settings.program.set(it.key(), it.value());
            else if (field->program)
                settings.problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{tab}: {name} had an unusable value; it is back at its default"),
                                                    {{"tab", translated(field->page)}, {"name", field->name()}}));
        }
    };
    read(environment, settings.unknownEnvironment);
    read(program, settings.unknownProgram);
}

}  // namespace

int defaultParallel()
{
    return std::max(1, QThread::idealThreadCount());
}

Settings loadSettings()
{
    Settings settings;
    QJsonObject data;
    try {
        data = QJsonDocument::fromJson(readText(settingsFile()).toUtf8()).object();
    } catch (const FileError &) {
        return settings;
    }
    settings.lastFolder = data["last_folder"_L1].toString();
    settings.includeSubfolders = data["include_subfolders"_L1].toBool(true);
    settings.lastProfile = data["last_profile"_L1].toString();
    settings.parallelVideos = whole(data["parallel_videos"_L1], settings.parallelVideos);
    if (settings.parallelVideos < 1)
        settings.parallelVideos = defaultParallel();
    settings.itemColumns = columnWidths(data["item_columns"_L1]);
    const QJsonObject places = data["window_places"_L1].toObject();
    for (auto it = places.begin(); it != places.end(); ++it) {
        if (it.value().isString())
            settings.windowPlaces.insert(it.key(), it.value().toString());
    }
    settings.sketchOpen = data["sketch_open"_L1].toBool(true);
    settings.sketchWidth = whole(data["sketch_width"_L1], settings.sketchWidth);
    settings.sketchSeconds = whole(data["sketch_seconds"_L1], settings.sketchSeconds);
    settings.sketchShape = data["sketch_shape"_L1].toString(settings.sketchShape);
    settings.shortcuts = checkedShortcuts(data["shortcuts"_L1]);
    readProgram(settings, data);
    for (const QString &known : {u"last_folder"_s, u"include_subfolders"_s, u"last_profile"_s, u"parallel_videos"_s, u"item_columns"_s,
                                 u"window_places"_s, u"sketch_open"_s, u"sketch_width"_s, u"sketch_seconds"_s, u"sketch_shape"_s,
                                 u"shortcuts"_s, u"program"_s, u"environment"_s})
        data.remove(known);
    settings.unknown = data;
    return settings;
}

void saveSettings(const Settings &settings)
{
    QJsonObject data = settings.unknown;
    data["last_folder"_L1] = settings.lastFolder;
    data["include_subfolders"_L1] = settings.includeSubfolders;
    data["last_profile"_L1] = settings.lastProfile;
    data["parallel_videos"_L1] = settings.parallelVideos;
    QJsonArray widths;
    for (const int width : settings.itemColumns)
        widths.append(width);
    data["item_columns"_L1] = widths;
    QJsonObject places;
    for (auto it = settings.windowPlaces.begin(); it != settings.windowPlaces.end(); ++it)
        places.insert(it.key(), it.value());
    data["window_places"_L1] = places;
    data["sketch_open"_L1] = settings.sketchOpen;
    data["sketch_width"_L1] = settings.sketchWidth;
    data["sketch_seconds"_L1] = settings.sketchSeconds;
    data["sketch_shape"_L1] = settings.sketchShape;
    QJsonObject shortcuts;
    for (auto it = settings.shortcuts.begin(); it != settings.shortcuts.end(); ++it)
        shortcuts.insert(it.key(), QJsonArray::fromStringList(it.value()));
    data["shortcuts"_L1] = shortcuts;
    QJsonObject program = settings.unknownProgram;
    const QJsonObject known = settings.program.toJson();
    for (auto it = known.begin(); it != known.end(); ++it)
        program.insert(it.key(), it.value());
    data["program"_L1] = program;
    if (!settings.unknownEnvironment.isEmpty())
        data["environment"_L1] = settings.unknownEnvironment;
    writeText(settingsFile(), QString::fromUtf8(QJsonDocument(data).toJson()));
}

}  // namespace thumbnails
