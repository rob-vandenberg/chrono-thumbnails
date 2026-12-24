// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/profile_store.h"

#include "config/fields.h"
#include "config/settings_folder.h"
#include "core/texts.h"

// --- Version ------------------------------------------------------------
// profile_store.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

ProfileStore::ProfileStore(const QString &chosen) : m_followed(chosen)
{
    readNames(chosen);
}

void ProfileStore::readNames(const QString &wanted)
{
    m_names = listProfiles();
    emit namesChanged();
    m_shown.clear();
    show(m_names.contains(wanted) ? wanted : m_names.value(0));
}

const Profile *ProfileStore::shown() const
{
    const auto found = m_visited.find(m_shown);
    return found == m_visited.end() ? nullptr : &found->second.now;
}

QString ProfileStore::problems() const
{
    const auto found = m_visited.find(m_shown);
    return found == m_visited.end() ? QString() : found->second.problems.join(u'\n');
}

void ProfileStore::show(const QString &name)
{
    if (!name.isEmpty() && !m_visited.contains(name)) {
        const LoadedProfile loaded = loadProfile(name);
        m_visited.emplace(name, Visited{loaded.profile, loaded.profile, loaded.problems});
    }
    m_shown = name;
    emit shownChanged();
}

void ProfileStore::change(const QString &key, const FieldValue &value)
{
    const auto found = m_visited.find(m_shown);
    if (found == m_visited.end())
        return;
    found->second.now.set(key, jsonOf(value));
    emit valueChanged();
}

void ProfileStore::restoreDefaults(const char *page)
{
    const auto found = m_visited.find(m_shown);
    if (found == m_visited.end())
        return;
    const FieldValues defaults(FieldValues::Of::Profile);
    for (const Field &field : allFields()) {
        if (qstrcmp(field.page, page) == 0)
            found->second.now.set(field.keyText(), jsonOf(defaults.value(QLatin1StringView(field.key))));
    }
    emit shownChanged();
    emit valueChanged();
}

void ProfileStore::add(const Profile &profile, const QStringList &problems)
{
    saveProfile(profile);
    m_visited.insert_or_assign(profile.name, Visited{profile, profile, problems});
    readNames(profile.name);
}

void ProfileStore::saveAs(const QString &name)
{
    const auto found = m_visited.find(m_shown);
    if (found == m_visited.end())
        return;
    Profile copy = found->second.now;
    copy.name = name;
    saveProfile(copy);
    m_visited.erase(found);
    m_visited.insert_or_assign(name, Visited{copy, copy, {}});
    readNames(name);
}

void ProfileStore::rename(const QString &name)
{
    const QString old = m_shown;
    renameProfile(old, name);
    auto visited = m_visited.extract(old);
    visited.key() = name;
    visited.mapped().now.name = name;
    visited.mapped().kept.name = name;
    m_visited.insert(std::move(visited));
    if (m_followed == old)
        m_followed = name;
    readNames(name);
}

void ProfileStore::remove()
{
    const QString name = m_shown;
    deleteProfile(name);
    m_visited.erase(name);
    if (m_followed == name)
        m_followed.reset();
    readNames({});
}

bool ProfileStore::hasChanges() const
{
    return std::any_of(m_visited.begin(), m_visited.end(), [](const auto &each) { return each.second.now != each.second.kept; });
}

void ProfileStore::save()
{
    QStringList failed;
    for (auto &[name, visited] : m_visited) {
        if (visited.now == visited.kept)
            continue;
        try {
            saveProfile(visited.now);
        } catch (const PersonError &error) {
            failed += translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profile {name} could not be saved ({reason})."),
                                 {{"name", name}, {"reason", error.message()}});
            continue;
        }
        visited.kept = visited.now;
        visited.problems.clear();
    }
    if (!failed.isEmpty())
        emit notSaved(failed.join(u'\n'));
}

void ProfileStore::revert()
{
    for (auto &[name, visited] : m_visited)
        visited.now = visited.kept;
    emit shownChanged();
}

}  // namespace thumbnails
