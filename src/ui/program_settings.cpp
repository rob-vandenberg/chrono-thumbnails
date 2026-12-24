// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/program_settings.h"

#include "chrono/look/program_scale.h"
#include "config/settings_folder.h"
#include "ui/application_setup.h"
#include "ui/language_switch.h"

// --- Version ------------------------------------------------------------
// program_settings.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

ProgramSettings::ProgramSettings(Settings settings, QSettings &windows, std::optional<chrono::Theme> themeOfThisRun)
    : m_values(std::move(settings)), m_windows(windows), m_themeOfThisRun(themeOfThisRun)
{
}

chrono::Theme ProgramSettings::theme() const
{
    return m_themeOfThisRun && !m_isThemeChosen ? *m_themeOfThisRun : themeOf(m_values.program.text("colour_scheme"_L1));
}

void ProgramSettings::chooseTheme(chrono::Theme theme)
{
    m_isThemeChosen = true;
    m_values.program.set(u"colour_scheme"_s, wordOf(theme));
    chrono::useTheme(theme);
}

void ProgramSettings::undoTheme()
{
    m_isThemeChosen = false;
    chrono::useTheme(theme());
}

void ProgramSettings::showAll()
{
    showLanguage(m_values.program.text("language"_L1));
    chrono::setProgramScale(m_values.program.whole("ui_scale"_L1));
    chrono::useTheme(theme());
}

QString ProgramSettings::keep()
{
    try {
        saveSettings(m_values);
    } catch (const FileError &error) {
        return error.message();
    }
    m_values.problems.clear();  // the whole file holds usable values now
    if (m_isThemeChosen)
        m_themeOfThisRun.reset();
    m_isThemeChosen = false;
    return {};
}

void ProgramSettings::keepQuietly()
{
    if (!m_values.problems.isEmpty())
        return;
    try {
        saveSettings(m_values);
    } catch (const FileError &) {
        // Never worth a message
    }
}

}  // namespace thumbnails
