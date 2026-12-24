// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/field_values.h"
#include "config/settings_folder.h"

#include <QStringList>

// --- Version ------------------------------------------------------------
// profile.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// A profile (D-012): a name and a value for every field of a sheet, kept as one JSON file. A profile file may be old, new or
// damaged: a missing field gets its default, an unknown one is kept as it is, and a value of the wrong kind falls back to its
// default with a line for the person.
namespace thumbnails {

struct Profile : FieldValues {
    explicit Profile(const QString &profileName = {}) : FieldValues(Of::Profile), name(profileName) {}

    QString name;
    QJsonObject unknown;  // fields of a newer version, or of the program in an older profile, kept unchanged

    bool operator==(const Profile &) const = default;
};

struct LoadedProfile {
    Profile profile;
    QStringList problems;  // one line per value that fell back to its default
};

// A file chosen for Import that holds no profile
class ProfileFileError : public PersonError { using PersonError::PersonError; };

LoadedProfile profileFromJson(const QString &name, const QString &text);
QString profileToJson(const Profile &profile);

QString fileOfProfile(const QString &name);
bool isValidProfileName(const QString &name);
// Why Windows refuses this name, a whole sentence; empty elsewhere or when it does not
QString windowsNameProblem(const QString &name);
QStringList listProfiles();

LoadedProfile loadProfile(const QString &name);
// These throw FileError or ValueError
void saveProfile(const Profile &profile);
void deleteProfile(const QString &name);
void renameProfile(const QString &from, const QString &to);

// Its name is the one in the file, else that of the file; throws ProfileFileError when the text is no profile
LoadedProfile importProfile(const QString &text, const QString &fileName);
void exportProfile(const Profile &profile, const QString &path);
// The name the person chose, with .json when it has no extension of its own
QString exportPath(const QString &chosen);

}  // namespace thumbnails
