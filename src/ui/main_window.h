// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/video_info.h"
#include "drawing/sheet_job.h"
#include "engine/jobs.h"
#include "ui/video_list.h"

#include <QMainWindow>
#include <QPointer>

#include <functional>
#include <map>

// --- Version ------------------------------------------------------------
// main_window.h 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class CAboutBox;
class CUpdater;
class CUpdateSteps;
class QComboBox;
class QDropEvent;
class QLabel;
class QProgressBar;
class QPushButton;
class QShortcut;
class QSpinBox;

namespace thumbnails {

class BackgroundRun;
class PreferencesWindow;
class ProgramSettings;
class SheetRun;

// The list of videos with everything that can be done with it, the profile for the run, and how far the run is (D-015, D-018)
class MainWindow : public QMainWindow {
    Q_OBJECT

public:
    explicit MainWindow(ProgramSettings &settings);

    // Another start of the program: this window comes to the front instead (D-019)
    void comeForward();
    // The automatic checks for updates; not in a test
    void startUpdateChecks();
    // Files, folders and addresses as the person gives them; `problems` stand above what this finds itself
    void importListFrom(const QString &name);
    void exportListTo(const QString &name);
    void addVideos(const QStringList &files, const QStringList &folders, QStringList problems = {}, const std::vector<Video> &addresses = {});
    PreferencesWindow *showPreferences(bool atProfile);
    void showAbout();
    bool isRunning() const;

signals:
    // A factory reset was asked for: everything is deleted once the windows are gone
    void resetAsked();

protected:
    void changeEvent(QEvent *event) override;
    void closeEvent(QCloseEvent *event) override;
    void dragEnterEvent(QDragEnterEvent *event) override;
    void dragLeaveEvent(QDragLeaveEvent *event) override;
    void dropEvent(QDropEvent *event) override;

private:
    struct Dropped {
        QStringList paths;
        std::vector<Video> addresses;
        QStringList foreign;  // what is neither
        bool isEmpty() const { return paths.isEmpty() && addresses.empty() && foreign.isEmpty(); }
    };

    QPushButton *button(const char *text, const char *hover, std::function<void()> action);
    QPushButton *signButton(const char *hover, std::function<void()> action);
    QLayout *lineAboveList();
    QLayout *columnRightOfList();
    QLayout *linesUnderList();
    QLayout *bottomLine();
    void connectUpdates();
    void takeKeys();

    void fillProfiles(const QString &chosen);
    void askFolder();
    void askFiles();
    void askAddresses();
    void importList();
    void exportList();
    Dropped droppedBy(const QDropEvent &event) const;
    QSet<QString> videoExtensions() const;
    void readLengths(const std::vector<Video> &videos);

    void pressSort(VideoList::SortBy by);
    void showSortButtons();
    void showIcons();
    void showButtons();
    void showMessage(const QStringList &lines);
    void addMessage(const QStringList &lines);

    void start();
    void videoFinished(const JobResult<SheetResult> &result);
    void runFinished();
    // Holds the run and asks whether to throw it away; true when the person said so
    bool askToAbort();
    void stop();
    // Ends the program without the question of Stop, for an update or a factory reset
    void leave();

    ProgramSettings &m_settings;
    VideoList *m_list;
    QComboBox *m_profiles;
    QPushButton *m_cogwheel;
    std::map<int, QPushButton *> m_moves;
    QLabel *m_sortLabel;
    QPushButton *m_sortName;
    QPushButton *m_sortDate;
    QPushButton *m_start;
    QPushButton *m_stop;
    QPushButton *m_remove;
    QPushButton *m_clearCompleted;
    QPushButton *m_clear;
    QPushButton *m_preferences;
    QLabel *m_progressLabel;
    QLabel *m_count;
    QProgressBar *m_progress;
    QLabel *m_message;
    QPushButton *m_addFolders;
    QPushButton *m_addFiles;
    QPushButton *m_addAddresses;
    QPushButton *m_import;
    QPushButton *m_export;
    QSpinBox *m_parallel;

    QStringList m_messageLines;
    std::map<QString, QShortcut *> m_shortcuts;  // by the key of the action
    QPointer<SheetRun> m_run;
    std::vector<QPointer<BackgroundRun>> m_lengthRuns;  // one per add: none stops another
    CUpdater *m_updater;
    CUpdateSteps *m_updateSteps;
    QPointer<CAboutBox> m_about;
    QPointer<PreferencesWindow> m_preferencesWindow;
    bool m_isLeaving = false;
};

}  // namespace thumbnails
