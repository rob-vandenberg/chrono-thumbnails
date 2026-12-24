// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "ui/field_editor.h"

#include <QWidget>

// --- Version ------------------------------------------------------------
// field_page.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class CSettingsSection;
class QVBoxLayout;

namespace thumbnails {

// The groups of one page of the Preferences window, built from the table of the fields (D-029). It is as wide and high as its
// groups need; the window puts it where it scrolls.
class FieldPage : public QWidget {
    Q_OBJECT

public:
    FieldPage(const char *page, FieldAccess access, QWidget *parent = nullptr);

    // Shows every value again, and what depends on them
    void showValues();
    // Greys what does nothing, shows only the box of the chosen answer and the group of the chosen layout type
    void showWhatApplies();
    const FieldEditors &editors() const { return m_editors; }

private:
    void addGroups(CSettingsSection *section, const QStringList &titles);
    void fill(QVBoxLayout *lines, const QString &title);

    const char *m_page;
    FieldAccess m_access;
    FieldEditors m_editors;
    std::map<QString, QWidget *> m_types;  // the group of each layout type, by the word of its answer
};

}  // namespace thumbnails
