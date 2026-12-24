// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "chrono/sections_window/c_settings_section.h"
#include "chrono/sections_window/pages/c_general_section.h"
#include "chrono/sections_window/pages/c_keyboard_shortcuts_section.h"
#include "ui/program_settings.h"

#include <functional>

// --- Version ------------------------------------------------------------
// program_part.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class CUpdater;

namespace thumbnails {

class FieldPage;

// The settings that are the same for every profile, as the Preferences window keeps or drops them: all in one file, written once
class ProgramPart : public QObject, public CSettingsPart {
    Q_OBJECT

public:
    explicit ProgramPart(ProgramSettings &settings);

    bool hasChanges() const override;
    void save() override;
    void revert() override;

signals:
    void notSaved(const QString &message);

private:
    ProgramSettings &m_settings;
    FieldValues m_keptProgram;
    Shortcuts m_keptShortcuts;
};

// The General page
class GeneralProgram : public CGeneralProgram {
public:
    GeneralProgram(ProgramSettings &settings, ProgramPart &part, CUpdater *updater, std::function<void()> resetAll);

    QList<Language> languages() const override;
    QString language() const override;
    QString defaultLanguage() const override;
    void setLanguage(const QString &code) override;
    Theme theme() const override;
    void setTheme(Theme theme) override;
    int scale() const override;
    void setScale(int percent) override;
    void save() override;
    QString factoryResetText() const override;
    void factoryReset() override { m_resetAll(); }
    CUpdater *updater() const override { return m_updater; }

private:
    ProgramSettings &m_settings;
    ProgramPart &m_part;
    CUpdater *m_updater;
    std::function<void()> m_resetAll;
};

// The page Keyboard shortcuts (D-039)
class ShortcutProgram : public CShortcutProgram {
public:
    explicit ShortcutProgram(ProgramSettings &settings) : m_settings(settings) {}

    QList<Action> actions() const override;
    QList<QKeySequence> keys(const QString &id) const override;
    QList<QKeySequence> defaultKeys(const QString &id) const override;
    void setKeys(const Keys &keys) override;
    void saveKeys() override {}  // with the other settings of the program, in one file
    bool isReserved(const QString &id, const QKeySequence &key) const override;
    bool mayShareKey(const QString &first, const QString &second) const override;

private:
    ProgramSettings &m_settings;
};

// The keys of an action as Qt has them
QList<QKeySequence> keysOf(const Shortcuts &shortcuts, const QString &action);

// A page of fields that are the same for every profile: Files, Extra files, Program
class ProgramPage : public CSettingsSection {
    Q_OBJECT

public:
    ProgramPage(const char *page, ProgramSettings &settings);

    QString title() const override;
    void restoreDefaults() override;
    // Kept and dropped by ProgramPart, together with the other pages
    bool hasChanges() const override { return false; }
    void save() override {}
    void revert() override {}
    void showValues();

signals:
    void refused(const QString &message);

private:
    const char *m_page;
    ProgramSettings &m_settings;
    FieldPage *m_fields;
};

}  // namespace thumbnails
