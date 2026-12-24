// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/profile.h"
#include "drawing/sheet_job.h"
#include "ui/background_run.h"

#include <QObject>
#include <QPointer>

#include <map>

// --- Version ------------------------------------------------------------
// sheet_run.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// One press of Start, from beginning to end: the sheets without a video are cleaned up when that is asked for, every video gets
// its sheets, and the sheets are put into one picture when that is asked for. Each part is a run in the background.
class SheetRun : public QObject {
    Q_OBJECT

public:
    enum class Phase { Cleaning, Videos, Combining };

    SheetRun(std::vector<Video> videos, Profile profile, FieldValues program, int parallel, QObject *parent);

    void start();
    // Held, no new video starts and the work waits; it counts for the part that takes over meanwhile too (D-018)
    void hold();
    void goOn();
    void cancel();
    bool isCancelled() const { return m_isCancelled; }
    bool wait(std::chrono::milliseconds time);

signals:
    void phaseChanged(thumbnails::SheetRun::Phase phase);
    void videoStarted(const QString &video);
    void videoProgress(const QString &video, int done, int total);
    void videoFinished(const thumbnails::JobResult<thumbnails::SheetResult> &result);
    // Lines for under the list
    void told(const QStringList &lines);
    void finished();

private:
    void takeOver(BackgroundRun *run, void (SheetRun::*next)());
    void clean(const QString &folder);
    void makeSheets();
    void combine();
    void end() { emit finished(); }

    std::vector<Video> m_videos;
    Profile m_profile;
    FieldValues m_program;
    int m_parallel;
    std::map<QString, QStringList> m_sheets;  // of each video, those it skipped as existing too
    QPointer<BackgroundRun> m_run;
    bool m_isHeld = false;
    bool m_isCancelled = false;
};

}  // namespace thumbnails
