// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "chrono/look/theme.h"
#include "config/settings.h"

#include <QObject>
#include <QSettings>

#include <optional>

// --- Version ------------------------------------------------------------
// program_settings.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// The settings of the program while it runs, one for all windows, and the way they show and are kept
class ProgramSettings : public QObject {
    Q_OBJECT

public:
    ProgramSettings(Settings settings, QSettings &windows, std::optional<chrono::Theme> themeOfThisRun);

    Settings &values() { return m_values; }
    const Settings &values() const { return m_values; }
    QSettings &windows() { return m_windows; }

    // The theme in use: started with --dark or --light that one, until another one is chosen in Preferences (D-037)
    chrono::Theme theme() const;
    void chooseTheme(chrono::Theme theme);
    // What was chosen since the last keep() counts no more
    void undoTheme();

    // Shows the language, the theme and the scale of the settings in every window
    void showAll();
    // Writes the settings file. Gives the reason when that fails, empty when it is written
    QString keep();
    // The same for what is only a convenience, such as the last folder: not while the file holds values this version could not
    // read, which would be lost, and without a message
    void keepQuietly();

signals:
    // The keyboard shortcuts were kept
    void shortcutsKept();

private:
    Settings m_values;
    QSettings &m_windows;
    std::optional<chrono::Theme> m_themeOfThisRun;
    bool m_isThemeChosen = false;
};

}  // namespace thumbnails
