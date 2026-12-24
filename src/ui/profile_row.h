// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QWidget>

#include <optional>

// --- Version ------------------------------------------------------------
// profile_row.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class CIconButton;
class QAction;
class QComboBox;
class QLabel;
class QMenu;
class QToolButton;

namespace thumbnails {

class ProfileStore;
class ProgramSettings;

// The row above the profile pages: the profile they show, what can be done with it, and the switch of the drawing (D-029)
class ProfileRow : public QWidget {
    Q_OBJECT

public:
    ProfileRow(ProfileStore &store, ProgramSettings &settings, QWidget *parent = nullptr);

    CIconButton *drawingButton() const { return m_drawing; }

signals:
    void message(const QString &text);

private:
    void showNames();
    void showButtons();
    // A name for a profile, asked until it can be used. `own` is the name of the profile that is renamed: it may stay, or
    // change only its case
    std::optional<QString> askName(const QString &title, const QString &start, const QString &label, const QString &own = {});
    void make();
    void rename();
    void remove();
    void saveAs();
    void importFile();
    void exportFile();

    ProfileStore &m_store;
    ProgramSettings &m_settings;
    QLabel *m_label;
    QComboBox *m_names;
    QToolButton *m_new;
    QToolButton *m_rename;
    QToolButton *m_delete;
    CIconButton *m_drawing;
    CIconButton *m_more;
    QMenu *m_menu;
    QAction *m_saveAs;
    QAction *m_import;
    QAction *m_export;
};

}  // namespace thumbnails
