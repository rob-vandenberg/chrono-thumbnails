// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/field_values.h"

#include <QHash>
#include <QObject>
#include <QPointer>

#include <functional>
#include <map>

// --- Version ------------------------------------------------------------
// field_editor.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class QHBoxLayout;
class QLabel;
class QRadioButton;

namespace thumbnails {

// What the editors of a page show and change
struct FieldAccess {
    std::function<FieldValue(const char *key)> current;
    std::function<void(const QString &key, const FieldValue &value)> change;
};

// The widget of one field: it shows a value and reports what the person changes, never what the program shows
class FieldEditor : public QObject {
    Q_OBJECT

public:
    FieldEditor(const Field &field, const FieldAccess &access, QObject *parent);

    const Field &field() const { return m_field; }
    QWidget *widget() const { return m_widget; }
    void show(const FieldValue &value);
    // The words before and after the widget, in the language in use; nothing when the field has none
    QLabel *label() const { return m_label; }
    QLabel *after() const { return m_after; }
    QLabel *makeLabel();
    QLabel *makeAfter();
    // Of a choice shown as round buttons: the button of each answer and the line it stands on, where a field may join it
    const std::map<QString, QRadioButton *> &options() const { return m_options; }
    QHBoxLayout *lineOf(const QString &answer) const { return m_lines.value(answer); }
    // Why it does nothing, when it is grey, and what it is for
    QString hover() const;
    // Off with the reason on hover while the field does nothing (D-029)
    void setIdle(const char *reason);

private:
    void report(const FieldValue &value);
    void makeRound();
    void makeTickBox();
    void makeWhole();
    void makeNumber();
    void makeList();
    void makeMenu();
    void makeColour();
    void makeFont();
    void makeLine();
    void makePath();
    void makePreset();
    void makeLayoutBox();
    void makeTemplate();
    void makeExtensions();

    const Field &m_field;
    FieldAccess m_access;
    QWidget *m_widget = nullptr;
    QLabel *m_label = nullptr;
    const char *m_reason = nullptr;  // not translated yet; nothing when the field counts
    QLabel *m_after = nullptr;
    std::function<void(const FieldValue &)> m_show;
    std::map<QString, QRadioButton *> m_options;
    QHash<QString, QHBoxLayout *> m_lines;
    bool m_isShowing = false;
};

using FieldEditors = std::map<QString, FieldEditor *>;

}  // namespace thumbnails
