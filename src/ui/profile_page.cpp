// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/profile_page.h"

#include "chrono/look/scaled_sizes.h"
#include "chrono/preview_panel/c_preview_panel.h"
#include "core/texts.h"
#include "ui/field_page.h"
#include "ui/language_switch.h"
#include "ui/profile_store.h"

#include <QScrollArea>
#include <QVBoxLayout>

// --- Version ------------------------------------------------------------
// profile_page.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

ProfilePage::ProfilePage(const char *page, ProfileStore &store, QAbstractButton *drawingSwitch, QSettings &windows)
    : m_page(page), m_store(store), m_place(new QWidget)
{
    constexpr int LeastPageWidth = 515;
    constexpr int LeastDrawingWidth = 240;
    constexpr int InPane = 6;
    m_fields = new FieldPage(page, {[this](const char *key) {
                                        const Profile *shown = m_store.shown();
                                        static const FieldValues defaults(FieldValues::Of::Profile);
                                        return (shown ? *shown : defaults).value(QLatin1StringView(key));
                                    },
                                    [this](const QString &key, const FieldValue &value) { m_store.change(key, value); }});
    // The page scrolls in a place of its own, so the drawing beside it stays where it is
    auto *scroll = new QScrollArea;
    scroll->setWidgetResizable(true);
    scroll->setFrameShape(QFrame::NoFrame);
    scroll->setWidget(m_fields);
    scroll->viewport()->setAutoFillBackground(false);
    m_fields->setAutoFillBackground(false);
    chrono::setScaledMinimumWidth(scroll, LeastPageWidth);
    chrono::setScaledMinimumWidth(m_place, LeastDrawingWidth);
    auto *room = new QVBoxLayout(m_place);
    chrono::setScaledMargins(room, QMargins(InPane, InPane, InPane, InPane));
    m_panel = new CPreviewPanel(this, scroll, m_place, drawingSwitch, windows, u"drawing"_s, true);
    m_panel->followSection();
    auto *rows = static_cast<QVBoxLayout *>(layout());
    rows->insertWidget(0, m_panel->splitter(), 1);
    rows->setStretch(1, 0);  // no room is left under it

    connect(&m_store, &ProfileStore::shownChanged, this, &ProfilePage::showValues);
    connect(&m_store, &ProfileStore::valueChanged, this, [this] {
        m_fields->showWhatApplies();
        emit changed();
    });
    showTranslated(this, [this] {
        m_fields->showWhatApplies();
        emit titleChanged();
    });
    showValues();
}

void ProfilePage::take(QWidget *drawing)
{
    m_place->layout()->addWidget(drawing);
}

QString ProfilePage::title() const
{
    return translated(m_page);
}

void ProfilePage::restoreDefaults()
{
    m_store.restoreDefaults(m_page);
}

bool ProfilePage::canRestoreDefaults() const
{
    return m_store.shown();
}

void ProfilePage::showValues()
{
    m_fields->showValues();
    m_fields->setEnabled(m_store.shown());
    emit changed();
}

}  // namespace thumbnails
