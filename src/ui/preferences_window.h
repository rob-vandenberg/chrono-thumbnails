// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "chrono/sections_window/c_preferences_window.h"
#include "ui/preview_window.h"
#include "ui/program_part.h"

#include <QPointer>

// --- Version ------------------------------------------------------------
// preferences_window.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class CUpdater;
class QShortcut;

namespace thumbnails {

class BackgroundRun;
class DrawingPane;
class ProfilePage;
class ProfileRow;
class ProfileStore;

// The one window with the settings (D-029): General, the five parts of a profile, and what is the same for every profile
class PreferencesWindow : public CPreferencesWindow {
    Q_OBJECT

public:
    enum class Page { General, Layout };
    PreferencesWindow(ProgramSettings &settings, CUpdater *updater, const QString &profile, std::function<void()> resetAll, QWidget *parent);
    ~PreferencesWindow() override;

    void showAt(Page page);
    // Makes the real sheet of this video and shows it
    void preview(const QString &video);

signals:
    // The window closed. The profile of the main window under its name of now, empty when it was deleted
    void closed(const QString &profile);

protected:
    void closeEvent(QCloseEvent *event) override;

private:
    ProfilePage *profilePage() const;
    void showSection();
    void draw();
    void takeKeys();
    void showPreviewButton();

    ProgramSettings &m_settings;
    ProfileStore *m_store;  // both parts are the window's
    ProgramPart *m_part;
    GeneralProgram m_general;
    ShortcutProgram m_shortcuts;
    ProfileRow *m_row;
    DrawingPane *m_drawing;
    QShortcut *m_drawingKey;
    int m_firstProfilePage = 0;
    QPointer<BackgroundRun> m_previewRun;
    QPointer<PreviewWindow> m_previewWindow;
};

}  // namespace thumbnails
