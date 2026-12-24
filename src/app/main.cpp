// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "chrono/look/ui_theme_file.h"
#include "chrono/program_restart/c_program_restart.h"
#include "config/fields.h"
#include "config/settings.h"
#include "config/settings_folder.h"
#include "engine/factory_reset.h"
#include "ui/application_setup.h"
#include "ui/background_run.h"
#include "ui/main_window.h"
#include "ui/own_windows.h"
#include "ui/program_settings.h"
#include "ui/single_copy.h"
#include "ui/window_settings.h"

#include <QApplication>
#include <QStyleHints>

#include <cstdlib>

// --- Version ------------------------------------------------------------
// main.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using namespace thumbnails;

namespace {

int run(int argc, char *argv[])
{
    const QStringList arguments = ownArguments(argc, argv);
    std::vector<char *> qtArguments = argumentsForQt(argc, argv);
    int count = int(qtArguments.size()) - 1;
    const QApplication application(count, qtArguments.data());
    setUpApplication();
    if (SingleCopy::tellRunning(SingleCopy::ownName(), qgetenv("XDG_ACTIVATION_TOKEN")))
        return 0;  // the one that runs comes to the front
    setDefaultLanguage(matchingLanguage(computerLanguages(QCoreApplication::applicationDirPath())));  // before the settings are read
    chrono::useApplicationColours(u":/ui-themes/ui-theme-dark.json"_s, u":/ui-themes/ui-theme-light.json"_s);

    bool isResetAsked = false;
    int result = 0;
    {
        Settings kept = loadSettings();
        const std::unique_ptr<QSettings> windows = openWindowSettings(kept);
        keepPlacesIn(windows.get());
        ProgramSettings settings(std::move(kept), *windows, themeAsked(arguments));
        settings.showAll();
        QObject::connect(QGuiApplication::styleHints(), &QStyleHints::colorSchemeChanged, &settings, [&settings] {
            if (settings.theme() == chrono::Theme::System)
                chrono::useTheme(chrono::Theme::System);
        });
        MainWindow window(settings);
        const SingleCopy copy;
        QObject::connect(&copy, &SingleCopy::called, &window, [&window](const QByteArray &token) {
            if (!token.isEmpty())  // on Wayland a window comes forward only with it
                qputenv("XDG_ACTIVATION_TOKEN", token);
            window.comeForward();
        });
        QObject::connect(&window, &MainWindow::resetAsked, &window, [&isResetAsked] { isResetAsked = true; });
        window.show();
        window.startUpdateChecks();
        result = QApplication::exec();
        keepPlacesIn(nullptr);
    }
    if (isResetAsked)  // after the windows, which keep their places at the end
        deleteAllSettings(settingsFolder());
    return result;
}

}  // namespace

int main(int argc, char *argv[])
{
    const int result = run(argc, argv);
    CProgramRestart::run();  // after an update or a factory reset
    if (BackgroundRun::isAnyBusy())
        std::_Exit(result);  // a video that would not stop in time does not hold the program
    return result;
}
