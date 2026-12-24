// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/profile_row.h"

#include "chrono/icon_button/c_icon_button.h"
#include "chrono/look/colour_table.h"
#include "chrono/look/scaled_sizes.h"
#include "chrono/look/window_colours.h"
#include "config/profile.h"
#include "config/settings_folder.h"
#include "core/paths.h"
#include "core/texts.h"
#include "ui/language_switch.h"
#include "ui/own_windows.h"
#include "ui/profile_store.h"
#include "ui/program_settings.h"

#include <QComboBox>
#include <QDir>
#include <QFileInfo>
#include <QHBoxLayout>
#include <QLabel>
#include <QMenu>
#include <QToolButton>

// --- Version ------------------------------------------------------------
// profile_row.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

const QString Suffix = u".json"_s;

QToolButton *signButton(const QString &sign)
{
    auto *button = new QToolButton;
    button->setText(sign);
    return button;
}

QString shownPath(const QString &path)
{
    return QDir::toNativeSeparators(path);
}

}  // namespace

ProfileRow::ProfileRow(ProfileStore &store, ProgramSettings &settings, QWidget *parent)
    : QWidget(parent)
    , m_store(store)
    , m_settings(settings)
    , m_label(new QLabel)
    , m_names(new QComboBox)
    , m_new(signButton(u"+"_s))
    , m_rename(signButton(u"\u270e"_s))
    , m_delete(signButton(u"\u2715"_s))
    , m_drawing(new CIconButton)
    , m_more(new CIconButton)
    , m_menu(new QMenu(this))
    , m_saveAs(m_menu->addAction(QString()))
    , m_import(m_menu->addAction(QString()))
    , m_export(m_menu->addAction(QString()))
{
    constexpr int Spacing = 6;
    constexpr int LeastNames = 200;
    constexpr int AbovePage = 12;
    chrono::setScaledMinimumWidth(m_names, LeastNames);
    m_drawing->setSymbol(u"\u24d8"_s);
    m_drawing->setCheckable(true);
    m_more->setSymbol(u"\u22ee"_s);
    auto *row = new QHBoxLayout(this);
    chrono::setScaledMargins(row, QMargins(0, 0, 0, AbovePage));
    chrono::setScaledSpacing(row, Spacing);
    for (QWidget *widget : std::initializer_list<QWidget *>{m_label, m_names, m_new, m_rename, m_delete})
        row->addWidget(widget);
    row->addStretch();
    row->addWidget(m_drawing);
    row->addWidget(m_more);

    showTranslated(this, [this] {
        m_label->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Profile:")));
        m_names->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profile the pages under Profiles show and change")));
        m_new->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "New profile, with the defaults")));
        m_rename->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Rename the profile")));
        m_drawing->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Show or hide the drawing of the sheet")));
        m_more->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "More")));
        m_saveAs->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Save as…")));
        m_import->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Import…")));
        m_export->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Export…")));
        showButtons();
    });
    showNames();
    connect(&m_store, &ProfileStore::namesChanged, this, &ProfileRow::showNames);
    connect(&m_store, &ProfileStore::shownChanged, this, &ProfileRow::showButtons);
    connect(m_names, &QComboBox::activated, this, [this] { m_store.show(m_names->currentText()); });
    connect(m_new, &QToolButton::clicked, this, &ProfileRow::make);
    connect(m_rename, &QToolButton::clicked, this, &ProfileRow::rename);
    connect(m_delete, &QToolButton::clicked, this, &ProfileRow::remove);
    connect(m_saveAs, &QAction::triggered, this, &ProfileRow::saveAs);
    connect(m_import, &QAction::triggered, this, &ProfileRow::importFile);
    connect(m_export, &QAction::triggered, this, &ProfileRow::exportFile);
    connect(m_more, &QToolButton::clicked, this, [this] {
        // Its right edge under that of the button, so it opens inside the window
        const QPoint corner = m_more->mapToGlobal(QPoint(m_more->width(), m_more->height()));
        m_menu->popup(corner - QPoint(m_menu->sizeHint().width(), 0));
    });
}

void ProfileRow::showNames()
{
    m_names->clear();
    m_names->addItems(m_store.names());
    showButtons();
}

void ProfileRow::showButtons()
{
    const Profile *shown = m_store.shown();
    m_names->setCurrentText(shown ? shown->name : QString());
    for (QWidget *widget : std::initializer_list<QWidget *>{m_rename, m_drawing})
        widget->setEnabled(shown);
    m_saveAs->setEnabled(shown);
    m_export->setEnabled(shown);
    const bool isLast = m_store.names().size() < 2;
    m_delete->setEnabled(shown && !isLast);
    m_delete->setToolTip(translated(isLast ? QT_TRANSLATE_NOOP("ChronoThumbnails", "The last profile cannot be deleted")
                                           : QT_TRANSLATE_NOOP("ChronoThumbnails", "Delete the profile")));
    const QColor red = chrono::coloursOf(this).colour(u"chrono-thumbnails"_s, u"delete"_s);
    m_delete->setStyleSheet(m_delete->isEnabled() ? u"QToolButton { color: %1; }"_s.arg(red.name()) : QString());
}

std::optional<QString> ProfileRow::askName(const QString &title, const QString &start, const QString &label, const QString &own)
{
    QString proposed = start;
    while (true) {
        const std::optional<QString> name = askText(this, title, label, proposed);
        if (!name)
            return {};
        if (!own.isEmpty() && name->compare(own, Qt::CaseInsensitive) == 0)
            return name;
        if (!isValidProfileName(*name)) {
            const QString problem = windowsNameProblem(*name);
            tell(this, title, problem.isEmpty() ? translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "A profile name cannot be empty, start or end with a space, "
                                                                                                  "start with a dot, or hold a slash."))
                                                : problem);
        } else if (QFileInfo::exists(fileOfProfile(*name))) {
            tell(this, title, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "A profile named {name} already exists."), {{"name", *name}}));
        } else {
            return name;
        }
        proposed = *name;
    }
}

namespace {

QString nameLabel()
{
    return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Profile name:"));
}

QString notSaved(const PersonError &error)
{
    return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profile could not be saved ({reason})."), {{"reason", error.message()}});
}

}  // namespace

void ProfileRow::make()
{
    const QString title = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "New profile"));
    const std::optional<QString> name = askName(title, {}, nameLabel());
    if (!name)
        return;
    try {
        m_store.add(Profile(*name));
    } catch (const PersonError &error) {
        tell(this, title, notSaved(error));
    }
}

void ProfileRow::saveAs()
{
    const Profile *shown = m_store.shown();
    if (!shown)
        return;
    const QString title = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Save the profile as"));
    const QString copy = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{original} copy"), {{"original", shown->name}});
    const std::optional<QString> name = askName(title, copy, nameLabel());
    if (!name)
        return;
    try {
        m_store.saveAs(*name);
    } catch (const PersonError &error) {
        tell(this, title, notSaved(error));
    }
}

void ProfileRow::rename()
{
    const Profile *shown = m_store.shown();
    if (!shown)
        return;
    const QString title = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Rename profile"));
    const QString old = shown->name;
    const std::optional<QString> name = askName(title, old, nameLabel(), old);
    if (!name || *name == old)
        return;
    try {
        m_store.rename(*name);
    } catch (const PersonError &error) {
        tell(this, title, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profile could not be renamed ({reason})."), {{"reason", error.message()}}));
    }
}

void ProfileRow::remove()
{
    const Profile *shown = m_store.shown();
    if (!shown || m_store.names().size() < 2)
        return;
    const QString title = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Delete profile"));
    if (!askYesNo(this, title, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Delete the profile {name}?"), {{"name", shown->name}})))
        return;
    try {
        m_store.remove();
    } catch (const PersonError &error) {
        tell(this, title, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profile could not be deleted ({reason})."), {{"reason", error.message()}}));
    }
}

void ProfileRow::importFile()
{
    const QString chosen = askOpenFile(this, {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Import a profile")), m_settings.values().lastFolder,
                                              translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Profiles (*{SUFFIX});;All files (*)"), {{"SUFFIX", Suffix}}),
                                              u"import_profile"_s});
    if (chosen.isEmpty())
        return;
    const QString title = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Import profile"));
    LoadedProfile loaded;
    QString text;
    try {
        text = readText(chosen);
        loaded = importProfile(text, QFileInfo(chosen).fileName());
    } catch (const ProfileFileError &error) {
        tell(this, title, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{chosen} could not be imported: {error}."),
                                     {{"chosen", shownPath(chosen)}, {"error", error.message()}}));
        return;
    } catch (const PersonError &error) {
        tell(this, title, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{chosen} could not be read ({reason})."),
                                     {{"chosen", shownPath(chosen)}, {"reason", error.message()}}));
        return;
    }
    if (QFileInfo::exists(fileOfProfile(loaded.profile.name))) {
        const std::optional<QString> name =
            askName(title, loaded.profile.name, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "A profile named {name} already exists. Name of the imported profile:"),
                                                           {{"name", loaded.profile.name}}));
        if (!name)
            return;
        loaded = profileFromJson(*name, text);  // checked again, so every line on a problem has the new name
    }
    try {
        m_store.add(loaded.profile, loaded.problems);
    } catch (const PersonError &error) {
        tell(this, title, notSaved(error));
        return;
    }
    emit message(loaded.problems.join(u'\n'));
}

void ProfileRow::exportFile()
{
    const Profile *shown = m_store.shown();
    if (!shown)
        return;
    const QString folder = m_settings.values().lastFolder;
    const QString chosen = askSaveFile(this,
                                       {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Export the profile")),
                                        folder.isEmpty() ? shown->name + Suffix : paths::joined(folder, shown->name + Suffix),
                                        translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Profiles (*{SUFFIX})"), {{"SUFFIX", Suffix}}), u"export_profile"_s},
                                       Suffix.mid(1));
    if (chosen.isEmpty())
        return;
    const QString path = exportPath(chosen);
    try {
        exportProfile(*shown, path);
    } catch (const PersonError &error) {
        tell(this, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Export profile")),
             translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profile could not be written to {path} ({reason})."),
                        {{"path", shownPath(path)}, {"reason", error.message()}}));
    }
}

}  // namespace thumbnails
