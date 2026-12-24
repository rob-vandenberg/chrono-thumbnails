// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "engine/jobs.h"

#include <QObject>
#include <QPointer>

#include <chrono>
#include <condition_variable>
#include <functional>
#include <memory>
#include <mutex>
#include <vector>

// --- Version ------------------------------------------------------------
// background_run.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// One run over a list of videos in a thread of its own. Every signal and every result comes in the thread of the window. A
// run belongs to no window: it deletes itself once it ended, also when its window is gone.
class BackgroundRun : public QObject {
    Q_OBJECT

public:
    template <typename Value>
    using Work = std::function<Value(const Video &, BackgroundRun &)>;
    template <typename Value>
    using Finished = std::function<void(const JobResult<Value> &)>;

    // `finished` is called for every video that started, for as long as the context lives
    template <typename Value>
    static BackgroundRun *make(std::vector<Video> videos, Work<Value> work, int parallel, QObject *context, Finished<Value> finished)
    {
        auto *run = new BackgroundRun;
        run->m_job = [run, videos = std::move(videos), work = std::move(work), parallel, context = QPointer<QObject>(context),
                      finished = std::move(finished)] {
            const std::function<Value(const Video &)> one = [run, &work](const Video &video) {
                emit run->started(video.text());
                return work(video, *run);
            };
            runJobs<Value>(videos, one, parallel, run->m_signal, [run, &context, &finished](const JobResult<Value> &result) {
                QMetaObject::invokeMethod(run, [context, finished, result] {
                    if (context)
                        finished(result);
                }, Qt::QueuedConnection);
            });
        };
        return run;
    }

    void start();
    void cancel() { m_signal.cancel(); }
    // No new video starts and every worker waits at its next step (D-018)
    void hold() { m_signal.hold(); }
    void goOn() { m_signal.goOn(); }
    const RunSignal &signal() const { return m_signal; }
    // True when the work ended within the time
    bool wait(std::chrono::milliseconds time);
    // Whether a run of the program still works: then the process must end without waiting for it
    static bool isAnyBusy();

signals:
    void started(const QString &video);
    void progress(const QString &video, int done, int total);
    void allDone();

private:
    BackgroundRun() = default;

    std::function<void()> m_job;
    RunSignal m_signal;
    // Held by the thread too: the run may be gone while its thread still tells that it ended
    struct End {
        std::mutex mutex;
        std::condition_variable changed;
        bool isReached = false;
    };
    std::shared_ptr<End> m_end = std::make_shared<End>();
};

}  // namespace thumbnails
