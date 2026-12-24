// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/texts.h"
#include "core/web_address.h"
#include "engine/run_signal.h"

#include <condition_variable>
#include <deque>
#include <functional>
#include <mutex>
#include <optional>
#include <thread>
#include <vector>

// --- Version ------------------------------------------------------------
// jobs.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Works on several videos at the same time (D-011), each in a thread of its own. A video that fails gives an error for that
// video only.
namespace thumbnails {

template <typename Value>
struct JobResult {
    Video video;
    std::optional<Value> value;
    QString error;           // the reason for the person when there is no value
    bool cancelled = false;  // the person cancelled it: no value and no reason either
};

// The reason of an error that no message was written for: a fault of the program, also printed where it is looked for
QString programFault(const std::exception &error);

// Hands over a result per started video, in the order they finish, in the calling thread. After a cancel no new video
// starts, and a held run starts none until it goes on; a video that never started gives no result.
template <typename Value>
void runJobs(const std::vector<Video> &videos, const std::function<Value(const Video &)> &work, int parallel, const RunSignal &signal,
             const std::function<void(const JobResult<Value> &)> &finished)
{
    if (parallel < 1)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "at least 1 video at the same time, not {parallel}"),
                                    {{"parallel", QString::number(parallel)}}));
    std::mutex mutex;
    std::condition_variable ready;
    std::deque<JobResult<Value>> results;
    size_t next = 0;
    const size_t threads = std::min(size_t(parallel), videos.size());
    size_t busy = threads;

    const auto one = [&work](const Video &video) -> JobResult<Value> {
        try {
            return {video, work(video), {}, false};
        } catch (const Cancelled &) {
            return {video, {}, {}, true};
        } catch (const PersonError &error) {
            return {video, {}, error.message(), false};
        } catch (const std::exception &error) {
            return {video, {}, programFault(error), false};
        }
    };
    const auto worker = [&] {
        while (true) {
            signal.waitWhileHeld();
            std::unique_lock lock(mutex);
            if (signal.isStopped() || next == videos.size())
                break;
            if (signal.isHeld())
                continue;  // held in the moment between the two lines
            const Video &video = videos[next++];
            lock.unlock();
            JobResult<Value> result = one(video);
            lock.lock();
            results.push_back(std::move(result));
            ready.notify_one();
        }
        const std::lock_guard lock(mutex);
        --busy;
        ready.notify_one();
    };

    std::vector<std::thread> pool;
    for (size_t at = 0; at < threads; ++at)
        pool.emplace_back(worker);
    std::unique_lock lock(mutex);
    while (true) {
        ready.wait(lock, [&] { return !results.empty() || busy == 0; });
        if (results.empty())
            break;
        const JobResult<Value> result = std::move(results.front());
        results.pop_front();
        lock.unlock();
        finished(result);
        lock.lock();
    }
    lock.unlock();
    for (std::thread &thread : pool)
        thread.join();
}

}  // namespace thumbnails
