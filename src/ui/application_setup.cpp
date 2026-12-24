// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/application_setup.h"

#include "chrono/look/library_look.h"
#include "chrono/look/scaled_style.h"

#include <QApplication>
#include <QDir>
#include <QFile>
#include <QFontDatabase>
#include <QIcon>
#include <QLocale>
#include <QStyleFactory>
#ifdef Q_OS_WIN
#include <windows.h>
#include <shellapi.h>
#endif

// --- Version ------------------------------------------------------------
// application_setup.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

std::vector<char *> argumentsForQt(int argc, char *argv[])
{
    static char noGrab[] = "-nograb";
    std::vector<char *> arguments(argv, argv + argc);
    arguments.push_back(noGrab);
    arguments.push_back(nullptr);
    return arguments;
}

QStringList ownArguments(int argc, char *argv[])
{
    QStringList arguments;
#ifdef Q_OS_WIN
    // What Windows gives in argv lacks every letter the code page of the computer does not have
    Q_UNUSED(argc)
    Q_UNUSED(argv)
    int count = 0;
    if (LPWSTR *all = CommandLineToArgvW(GetCommandLineW(), &count)) {
        for (int at = 0; at < count; ++at)
            arguments += QString::fromWCharArray(all[at]);
        LocalFree(all);
    }
#else
    for (int at = 0; at < argc; ++at)
        arguments += QString::fromLocal8Bit(argv[at]);
#endif
    return arguments;
}

std::optional<chrono::Theme> themeAsked(const QStringList &arguments)
{
    std::optional<chrono::Theme> asked;
    for (const QString &argument : arguments.mid(1)) {
        if (argument == "--dark"_L1)
            asked = chrono::Theme::Dark;
        else if (argument == "--light"_L1)
            asked = chrono::Theme::Light;
    }
    return asked;
}

namespace {

// A computer without a Japanese font gets the one that comes with the program, for this program only (D-033)
void useJapaneseFontWhenMissing()
{
    if (!QFontDatabase::families(QFontDatabase::Japanese).isEmpty())
        return;
    const QDir fonts(QCoreApplication::applicationDirPath() + "/fonts"_L1);
    for (const QString &file : {u"NotoSansJP-Regular.otf"_s, u"NotoSansJP-Bold.otf"_s}) {
        const int number = QFontDatabase::addApplicationFont(fonts.filePath(file));
        for (const QString &family : QFontDatabase::applicationFontFamilies(number)) {
            for (const QChar::Script script : {QChar::Script_Common, QChar::Script_Han, QChar::Script_Hiragana, QChar::Script_Katakana}) {
                if (!QFontDatabase::applicationFallbackFontFamilies(script).contains(family))
                    QFontDatabase::addApplicationFallbackFontFamily(script, family);
            }
        }
    }
}

}  // namespace

void setUpApplication()
{
    QApplication::setApplicationName(u"chrono-thumbnails"_s);
    QApplication::setApplicationVersion(QStringLiteral(THUMBNAILS_VERSION));
    // Empty on purpose: Qt adds a display name to the title of every window, and the name belongs in that of the main window
    QApplication::setApplicationDisplayName(QString());
    QApplication::setDesktopFileName(u"chrono-thumbnails"_s);
    QApplication::setWindowIcon(QIcon(u":/art/chrono-thumbnails.svg"_s));
    QApplication::setStyle(new chrono::ScaledStyle(QStyleFactory::create(u"Fusion"_s)));
    // The fonts a sheet can use on every computer (D-020)
    const QDir fonts(u":/fonts"_s);
    for (const QString &file : fonts.entryList(QDir::Files))
        QFontDatabase::addApplicationFont(fonts.filePath(file));
    useJapaneseFontWhenMissing();
    chrono::useLibraryLook();
}

QStringList computerLanguages(const QString &programFolder)
{
    QStringList languages;
#ifdef Q_OS_WIN
    QFile installed(programFolder + "/language.txt"_L1);  // written by the setup (D-037)
    if (installed.open(QIODevice::ReadOnly))
        languages += QString::fromUtf8(installed.readAll()).trimmed();
#else
    Q_UNUSED(programFolder)
#endif
    return languages + QLocale::system().uiLanguages();
}

chrono::Theme themeOf(const QString &word)
{
    return word == "light"_L1 ? chrono::Theme::Light : word == "dark"_L1 ? chrono::Theme::Dark : chrono::Theme::System;
}

QString wordOf(chrono::Theme theme)
{
    switch (theme) {
    case chrono::Theme::Light:
        return u"light"_s;
    case chrono::Theme::Dark:
        return u"dark"_s;
    case chrono::Theme::System:
        break;
    }
    return u"system"_s;
}

CUpdateCheck::HowOften howOftenOf(const QString &word)
{
    return word == "off"_L1 ? CUpdateCheck::HowOften::Never : CUpdateCheck::howOftenFromName(word);
}

QString wordOf(CUpdateCheck::HowOften often)
{
    return often == CUpdateCheck::HowOften::Never ? u"off"_s : CUpdateCheck::nameOf(often);
}

}  // namespace thumbnails
