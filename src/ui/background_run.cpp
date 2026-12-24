// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/background_run.h"

#include <atomic>
#include <thread>

// --- Version ------------------------------------------------------------
// background_run.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

namespace {
std::atomic<int> busyRuns = 0;
}

void BackgroundRun::start()
{
    ++busyRuns;
    connect(this, &BackgroundRun::allDone, this, &QObject::deleteLater, Qt::QueuedConnection);
    std::thread([this, end = m_end] {
        m_job();
        // Queued, so it comes after the last result. The run may be gone from here on
        QMetaObject::invokeMethod(this, &BackgroundRun::allDone, Qt::QueuedConnection);
        const std::lock_guard lock(end->mutex);
        end->isReached = true;
        --busyRuns;
        end->changed.notify_all();
    }).detach();
}

bool BackgroundRun::wait(std::chrono::milliseconds time)
{
    std::unique_lock lock(m_end->mutex);
    return m_end->changed.wait_for(lock, time, [this] { return m_end->isReached; });
}

bool BackgroundRun::isAnyBusy()
{
    return busyRuns > 0;
}

}  // namespace thumbnails
