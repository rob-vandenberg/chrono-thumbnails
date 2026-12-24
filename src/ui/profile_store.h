// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "chrono/sections_window/c_settings_section.h"
#include "config/profile.h"

#include <QObject>

#include <map>
#include <optional>

// --- Version ------------------------------------------------------------
// profile_store.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// The profiles as the Preferences window changes them: every one that was shown stays as it was changed, until OK or Apply
// keeps them all or Cancel drops them (D-029). A new name, a copy and a deletion are done at once.
class ProfileStore : public QObject, public CSettingsPart {
    Q_OBJECT

public:
    explicit ProfileStore(const QString &chosen);

    const QStringList &names() const { return m_names; }
    // The profile the pages show; nothing when there is none
    const Profile *shown() const;
    // The values that could not be used when it was read
    QString problems() const;
    void show(const QString &name);
    void change(const QString &key, const FieldValue &value);
    void restoreDefaults(const char *page);

    // These write to disk; they throw FileError or ValueError
    void add(const Profile &profile, const QStringList &problems = {});
    // A copy of the profile as shown; the one it came from is again as it was saved
    void saveAs(const QString &name);
    void rename(const QString &name);
    void remove();

    // The profile of the main window under its name of now; nothing when it was deleted
    const std::optional<QString> &followed() const { return m_followed; }

    bool hasChanges() const override;
    void save() override;
    void revert() override;

signals:
    void namesChanged();
    // Another profile, or the same one with other values
    void shownChanged();
    void valueChanged();
    void notSaved(const QString &message);

private:
    struct Visited {
        Profile now;
        Profile kept;
        QStringList problems;
    };
    void readNames(const QString &wanted);

    QStringList m_names;
    std::map<QString, Visited> m_visited;
    QString m_shown;
    std::optional<QString> m_followed;
};

}  // namespace thumbnails
