// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/language_switch.h"

#include "chrono/regional_formats/c_regional_formats.h"

#include <QApplication>
#include <QEvent>
#include <QTranslator>
#include <QWidget>

#include <utility>
#include <vector>

// --- Version ------------------------------------------------------------
// language_switch.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

const QString SettersName = u"thumbnails-translated-texts"_s;

class TextSetters : public QObject {
public:
    explicit TextSetters(QWidget *owner) : QObject(owner)
    {
        setObjectName(SettersName);
        owner->installEventFilter(this);
    }
    void add(std::function<void()> setTexts) { m_setters.push_back(std::move(setTexts)); }

protected:
    bool eventFilter(QObject *watched, QEvent *event) override
    {
        if (watched == parent() && event->type() == QEvent::LanguageChange) {
            // By number: a setter may add another one
            for (size_t at = 0; at < m_setters.size(); ++at)
                m_setters[at]();
        }
        return false;
    }

private:
    std::vector<std::function<void()>> m_setters;
};

QString &shownCode()
{
    static QString code = u"en_US"_s;
    return code;
}

}  // namespace

QString shownLanguage()
{
    return shownCode();
}

void showLanguage(const QString &code)
{
    static QTranslator program;
    static QTranslator library;
    static QTranslator qtTexts;
    CRegionalFormats::setProgramLanguage(code);
    if (code == shownCode())
        return;
    shownCode() = code;
    for (QTranslator *translator : {&qtTexts, &library, &program})
        QApplication::removeTranslator(translator);
    // US English is in the code itself. Each language has the three files; those of British English lack Qt's
    const std::pair<QTranslator *, QString> files[] = {
        {&qtTexts, u"qtbase_"_s}, {&library, u"chrono-cpp-library_"_s}, {&program, u"chrono-thumbnails_"_s}};
    for (const auto &[translator, name] : files) {
        if (code != "en_US"_L1 && translator->load(":/i18n/"_L1 + name + code))
            QApplication::installTranslator(translator);
    }
}

void showTranslated(QWidget *owner, std::function<void()> setTexts)
{
    setTexts();
    auto *setters = dynamic_cast<TextSetters *>(owner->findChild<QObject *>(SettersName, Qt::FindDirectChildrenOnly));
    if (!setters)
        setters = new TextSetters(owner);
    setters->add(std::move(setTexts));
}

}  // namespace thumbnails
