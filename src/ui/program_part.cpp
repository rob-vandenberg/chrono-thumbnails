// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/program_part.h"

#include "chrono/look/program_scale.h"
#include "chrono/updates/c_updater.h"
#include "core/texts.h"
#include "ui/application_setup.h"
#include "ui/field_page.h"
#include "ui/language_switch.h"

#include <QKeySequence>
#include <QVBoxLayout>

// --- Version ------------------------------------------------------------
// program_part.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

ProgramPart::ProgramPart(ProgramSettings &settings)
    : m_settings(settings), m_keptProgram(settings.values().program), m_keptShortcuts(settings.values().shortcuts)
{
}

bool ProgramPart::hasChanges() const
{
    return m_settings.values().program != m_keptProgram || m_settings.values().shortcuts != m_keptShortcuts;
}

void ProgramPart::save()
{
    if (!hasChanges() && m_settings.values().problems.isEmpty())
        return;
    if (const QString reason = m_settings.keep(); !reason.isEmpty()) {
        emit notSaved(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The settings could not be saved ({reason}); they apply until the program closes."),
                                 {{"reason", reason}}));
        return;
    }
    m_keptProgram = m_settings.values().program;
    m_keptShortcuts = m_settings.values().shortcuts;
    emit m_settings.shortcutsKept();
}

void ProgramPart::revert()
{
    m_settings.values().program = m_keptProgram;
    m_settings.values().shortcuts = m_keptShortcuts;
    m_settings.undoTheme();
    m_settings.showAll();
}

GeneralProgram::GeneralProgram(ProgramSettings &settings, ProgramPart &part, CUpdater *updater, std::function<void()> resetAll)
    : m_settings(settings), m_part(part), m_updater(updater), m_resetAll(std::move(resetAll))
{
}

QList<CGeneralProgram::Language> GeneralProgram::languages() const
{
    QList<Language> languages;
    for (const Choice &choice : languageChoices())
        languages.append({QString::fromLatin1(choice.value), QString::fromUtf8(choice.shown)});
    return languages;
}

QString GeneralProgram::language() const
{
    return m_settings.values().program.text("language"_L1);
}

QString GeneralProgram::defaultLanguage() const
{
    return FieldValues(FieldValues::Of::Program).text("language"_L1);
}

void GeneralProgram::setLanguage(const QString &code)
{
    m_settings.values().program.set(u"language"_s, code);
    showLanguage(code);
}

CGeneralProgram::Theme GeneralProgram::theme() const
{
    switch (m_settings.theme()) {
    case chrono::Theme::Light:
        return Theme::Light;
    case chrono::Theme::Dark:
        return Theme::Dark;
    case chrono::Theme::System:
        break;
    }
    return Theme::System;
}

void GeneralProgram::setTheme(Theme theme)
{
    m_settings.chooseTheme(theme == Theme::Light ? chrono::Theme::Light : theme == Theme::Dark ? chrono::Theme::Dark : chrono::Theme::System);
}

int GeneralProgram::scale() const
{
    return m_settings.values().program.whole("ui_scale"_L1);
}

void GeneralProgram::setScale(int percent)
{
    m_settings.values().program.set(u"ui_scale"_s, percent);
    chrono::setProgramScale(percent);
}

void GeneralProgram::save()
{
    // The page hands how often to check to the updater itself; settings.json keeps it too, as it always did
    if (!m_updater)
        return;
    const QString often = wordOf(m_updater->howOften());
    if (often == m_settings.values().program.text("update_check"_L1))
        return;
    const bool hasFailed = m_part.hasChanges();  // the other settings were kept just before; a failure was told then
    m_settings.values().program.set(u"update_check"_s, often);
    if (!hasFailed)
        m_part.save();
}

QString GeneralProgram::factoryResetText() const
{
    return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Every profile, template and setting will be deleted. Backup your data first if you want to keep "
                                                            "them. A factory reset cannot be undone."));
}

namespace {

const Action *actionOf(const QString &id)
{
    for (const Action &action : allActions()) {
        if (id == QLatin1StringView(action.key))
            return &action;
    }
    return nullptr;
}

QKeySequence portableKey(const QString &key)
{
    return QKeySequence(key, QKeySequence::PortableText);
}

}  // namespace

QList<QKeySequence> keysOf(const Shortcuts &shortcuts, const QString &action)
{
    QList<QKeySequence> keys;
    for (const QString &key : shortcuts.value(action))
        keys += portableKey(key);
    return keys;
}

QList<CShortcutProgram::Action> ShortcutProgram::actions() const
{
    QList<Action> actions;
    for (const thumbnails::Action &action : allActions()) {
        const char *group = action.window == ActionWindow::Main ? QT_TRANSLATE_NOOP("ChronoThumbnails", "Main window")
                                                                : QT_TRANSLATE_NOOP("ChronoThumbnails", "Preferences window");
        actions.append({.id = QString::fromLatin1(action.key), .group = translated(group), .name = translated(action.name)});
    }
    return actions;
}

QList<QKeySequence> ShortcutProgram::keys(const QString &id) const
{
    return keysOf(m_settings.values().shortcuts, id);
}

QList<QKeySequence> ShortcutProgram::defaultKeys(const QString &id) const
{
    return keysOf(defaultShortcuts(), id);
}

void ShortcutProgram::setKeys(const Keys &keys)
{
    for (auto it = keys.begin(); it != keys.end(); ++it) {
        QStringList texts;
        for (const QKeySequence &key : it.value())
            texts += key.toString(QKeySequence::PortableText);
        m_settings.values().shortcuts.insert(it.key(), texts);
    }
}

bool ShortcutProgram::isReserved(const QString &, const QKeySequence &key) const
{
    return isReservedKey(key.toString(QKeySequence::PortableText));
}

bool ShortcutProgram::mayShareKey(const QString &first, const QString &second) const
{
    const thumbnails::Action *one = actionOf(first);
    const thumbnails::Action *other = actionOf(second);
    return one && other && one->window != other->window;  // only one window has the keyboard
}

ProgramPage::ProgramPage(const char *page, ProgramSettings &settings) : m_page(page), m_settings(settings)
{
    m_fields = new FieldPage(page, {[this](const char *key) { return m_settings.values().program.value(QLatin1StringView(key)); },
                                    [this](const QString &key, const FieldValue &value) {
                                        try {
                                            m_settings.values().program.set(key, jsonOf(value));
                                        } catch (const ValueError &) {
                                            emit refused(translated(QT_TRANSLATE_NOOP(
                                                "ChronoThumbnails", "This value cannot be used; the setting keeps its previous value.")));
                                            return;
                                        }
                                        m_fields->showWhatApplies();
                                        emit changed();
                                    }});
    static_cast<QVBoxLayout *>(layout())->insertWidget(0, m_fields);
    showTranslated(this, [this] {
        m_fields->showWhatApplies();  // the reasons on hover
        emit titleChanged();
    });
}

QString ProgramPage::title() const
{
    return translated(m_page);
}

void ProgramPage::restoreDefaults()
{
    const FieldValues defaults(FieldValues::Of::Program);
    for (const auto &[key, editor] : m_fields->editors())
        m_settings.values().program.set(key, jsonOf(defaults.value(QLatin1StringView(editor->field().key))));
    showValues();
    emit changed();
}

void ProgramPage::showValues()
{
    m_fields->showValues();
}

}  // namespace thumbnails
