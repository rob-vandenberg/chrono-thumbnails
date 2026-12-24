// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "chrono/sections_window/c_settings_section.h"

// --- Version ------------------------------------------------------------
// profile_page.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class CPreviewPanel;
class QAbstractButton;
class QSettings;

namespace thumbnails {

class FieldPage;
class ProfileStore;

// One of the five parts of a profile, with room for the drawing of the sheet at its right (D-029)
class ProfilePage : public CSettingsSection {
    Q_OBJECT

public:
    ProfilePage(const char *page, ProfileStore &store, QAbstractButton *drawingSwitch, QSettings &windows);

    const char *page() const { return m_page; }
    // The one drawing pane stands on the page that shows
    void take(QWidget *drawing);
    CPreviewPanel *panel() const { return m_panel; }

    QString title() const override;
    void restoreDefaults() override;
    bool canRestoreDefaults() const override;
    // The profiles are kept and dropped together, by ProfileStore
    bool hasChanges() const override { return false; }
    void save() override {}
    void revert() override {}

private:
    void showValues();

    const char *m_page;
    ProfileStore &m_store;
    FieldPage *m_fields;
    QWidget *m_place;
    CPreviewPanel *m_panel;
};

}  // namespace thumbnails
