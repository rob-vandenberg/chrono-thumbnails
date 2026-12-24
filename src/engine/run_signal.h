// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <chrono>
#include <condition_variable>
#include <mutex>

// --- Version ------------------------------------------------------------
// run_signal.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// A video stopped because the run was cancelled; it has no message
class Cancelled {};

// What a worker asks between its steps
class StopSignal {
public:
    virtual ~StopSignal() = default;
    virtual bool isStopped() const = 0;
    // Waits here while the run is held
    virtual void waitWhileHeld() const = 0;
    // Waits while the run is held; throws Cancelled when the work is to stop
    void checkPoint() const;
};

// The signal of one run: it can be cancelled, and it can be held, where every worker waits at its next step until the run
// goes on (D-018).
class RunSignal : public StopSignal {
public:
    // Cancels the run and lets it go, so no worker stays waiting
    void cancel();
    void hold();
    void goOn();
    bool isStopped() const override;
    bool isHeld() const;
    void waitWhileHeld() const override;
    // How long the run has stood held until now
    std::chrono::steady_clock::duration heldTime() const;

private:
    mutable std::mutex m_mutex;
    mutable std::condition_variable m_going;
    bool m_cancelled = false;
    bool m_held = false;
    std::chrono::steady_clock::time_point m_heldSince;
    std::chrono::steady_clock::duration m_heldBefore{};
};

// The longest time for one sheet (D-017): it stops one video when its time is over or the run is cancelled. The time the run
// stands held does not count.
class SheetDeadline : public StopSignal {
public:
    // No limit for 0 seconds
    SheetDeadline(const RunSignal &run, double seconds);
    bool isStopped() const override;
    void waitWhileHeld() const override { m_run.waitWhileHeld(); }
    // The time ran out; false when the person cancelled
    bool isTimedOut() const;

private:
    const RunSignal &m_run;
    std::chrono::duration<double> m_limit;
    std::chrono::steady_clock::time_point m_start = std::chrono::steady_clock::now();
    std::chrono::steady_clock::duration m_heldAtStart;
};

}  // namespace thumbnails
