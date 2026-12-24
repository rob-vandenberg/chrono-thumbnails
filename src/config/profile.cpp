// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/profile.h"

#include "config/choices.h"
#include "core/paths.h"

#include <QDir>
#include <QFileInfo>
#include <QJsonDocument>

#include <algorithm>

// --- Version ------------------------------------------------------------
// profile.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr qsizetype LongestNameBytes = 200;  // the file of a name must fit the 255 bytes a file name may have

// Several files for one video as an older version kept it, the same for every profile then
bool oldSeveralFiles()
{
    try {
        return QJsonDocument::fromJson(readText(settingsFile()).toUtf8())["program"_L1]["multi_files_on"_L1].toBool();
    } catch (const FileError &) {
        return false;
    }
}

}  // namespace

LoadedProfile profileFromJson(const QString &name, const QString &text)
{
    LoadedProfile loaded{Profile(name), {}};
    QJsonParseError error;
    const QJsonDocument document = QJsonDocument::fromJson(text.toUtf8(), &error);
    if (error.error != QJsonParseError::NoError) {
        loaded.problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name}: the profile file is damaged; every value is back at its default"), {{"name", name}}));
        return loaded;
    }
    if (!document["values"_L1].isObject()) {
        loaded.problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name}: the profile file holds no values; every value is back at its default"), {{"name", name}}));
        return loaded;
    }
    QJsonObject stored = document["values"_L1].toObject();
    const bool several = !stored.contains("overflow"_L1) && stored["specific_step_extend"_L1].toBool() && oldSeveralFiles();
    const QJsonObject choices = profileChoices(stored, several);
    for (auto it = choices.begin(); it != choices.end(); ++it)
        stored.insert(it.key(), it.value());
    for (auto it = stored.constBegin(); it != stored.constEnd(); ++it) {
        const Field *field = fieldOf(it.key());
        if (!field || field->program)
            loaded.profile.unknown.insert(it.key(), it.value());
        else if (checkedValue(*field, it.value()))
            loaded.profile.set(it.key(), it.value());
        else
            loaded.problems.append(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{profile}: {field} had an unusable value; it is back at its default"),
                                              {{"profile", name}, {"field", field->name()}}));
    }
    return loaded;
}

QString profileToJson(const Profile &profile)
{
    QJsonObject values = profile.unknown;
    const QJsonObject known = profile.toJson();
    for (auto it = known.begin(); it != known.end(); ++it)
        values.insert(it.key(), it.value());
    return QString::fromUtf8(QJsonDocument(QJsonObject{{u"format"_s, 1}, {u"name"_s, profile.name}, {u"values"_s, values}}).toJson());
}

QString fileOfProfile(const QString &name)
{
    return profileFolder() + u'/' + name + ".json"_L1;
}

QString windowsNameProblem(const QString &name)
{
    if (!OnWindows)
        return {};
    return filled(nameProblem(name, true), {{"what", translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profile name"))}, {"name", name}});
}

bool isValidProfileName(const QString &name)
{
    return !name.isEmpty() && name.trimmed() == name && !name.contains(u'/') && !name.contains(QChar(0)) && !name.startsWith(u'.')
        && name.toUtf8().size() <= LongestNameBytes && windowsNameProblem(name).isEmpty();
}

QStringList listProfiles()
{
    QStringList names;
    for (const QFileInfo &file : QDir(profileFolder()).entryInfoList(QDir::Files | QDir::Hidden)) {
        const QString name = file.fileName().chopped(5);
        if (file.fileName().endsWith(".json"_L1) && isValidProfileName(name))
            names.append(name);
    }
    std::ranges::stable_sort(names, [](const QString &one, const QString &other) { return one.toCaseFolded() < other.toCaseFolded(); });
    return names;
}

LoadedProfile loadProfile(const QString &name)
{
    try {
        return profileFromJson(name, readText(fileOfProfile(name)));
    } catch (const FileError &error) {
        return {Profile(name), {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name}: the profile could not be read ({reason}); every value is at its default"),
                                           {{"name", name}, {"reason", error.message()}})}};
    }
}

void saveProfile(const Profile &profile)
{
    if (!isValidProfileName(profile.name))
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name!r} cannot be a profile name"), {{"name!r", u'"' + profile.name + u'"'}}));
    writeText(fileOfProfile(profile.name), profileToJson(profile));
}

void deleteProfile(const QString &name)
{
    QFile file(fileOfProfile(name));
    if (file.exists() && !file.remove())
        throw FileError(reasonOf(file));
}

void renameProfile(const QString &from, const QString &to)
{
    if (!isValidProfileName(to))
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{new!r} cannot be a profile name"), {{"new!r", u'"' + to + u'"'}}));
    // A change of case alone is a rename, also where the system sees the two names as one file
    const QFileInfo taken(fileOfProfile(to));
    const bool caseOnly = to.compare(from, Qt::CaseInsensitive) == 0 && taken == QFileInfo(fileOfProfile(from));
    if (taken.exists() && !caseOnly)
        throw FileError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "a profile named {new} already exists"), {{"new", to}}));
    if (!QDir().rename(fileOfProfile(from), fileOfProfile(to))) {
        QFile file(fileOfProfile(from));
        file.rename(fileOfProfile(to));
        if (file.error() != QFileDevice::NoError)
            throw FileError(reasonOf(file));
    }
}

LoadedProfile importProfile(const QString &text, const QString &fileName)
{
    QJsonParseError error;
    const QJsonDocument document = QJsonDocument::fromJson(text.toUtf8(), &error);
    if (error.error != QJsonParseError::NoError)
        throw ProfileFileError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the file is no profile: it is not a JSON file")));
    if (!document["values"_L1].isObject())
        throw ProfileFileError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the file is no profile: it holds no profile values")));
    const QString ofFile = fileName.endsWith(".json"_L1) ? paths::stemOf(fileName) : fileName;
    for (const QString &name : {document["name"_L1].toString(), ofFile}) {
        if (isValidProfileName(name))
            return profileFromJson(name, text);
    }
    return profileFromJson(u"Imported"_s, text);
}

void exportProfile(const Profile &profile, const QString &path)
{
    writeText(path, profileToJson(profile));
}

QString exportPath(const QString &chosen)
{
    const QString name = paths::nameOf(QDir::fromNativeSeparators(chosen));
    return paths::stemOf(name) == name ? chosen + ".json"_L1 : chosen;
}

}  // namespace thumbnails
