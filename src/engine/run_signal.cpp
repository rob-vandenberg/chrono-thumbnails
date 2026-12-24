// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/run_signal.h"

// --- Version ------------------------------------------------------------
// run_signal.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using Clock = std::chrono::steady_clock;

namespace thumbnails {

void StopSignal::checkPoint() const
{
    waitWhileHeld();
    if (isStopped())
        throw Cancelled();
}

void RunSignal::cancel()
{
    {
        const std::lock_guard lock(m_mutex);
        m_cancelled = true;
    }
    goOn();
}

void RunSignal::hold()
{
    const std::lock_guard lock(m_mutex);
    if (m_cancelled || m_held)
        return;  // a cancelled run is never left held
    m_held = true;
    m_heldSince = Clock::now();
}

void RunSignal::goOn()
{
    {
        const std::lock_guard lock(m_mutex);
        if (m_held)
            m_heldBefore += Clock::now() - m_heldSince;
        m_held = false;
    }
    m_going.notify_all();
}

bool RunSignal::isStopped() const
{
    const std::lock_guard lock(m_mutex);
    return m_cancelled;
}

bool RunSignal::isHeld() const
{
    const std::lock_guard lock(m_mutex);
    return m_held;
}

void RunSignal::waitWhileHeld() const
{
    std::unique_lock lock(m_mutex);
    m_going.wait(lock, [this] { return !m_held; });
}

Clock::duration RunSignal::heldTime() const
{
    const std::lock_guard lock(m_mutex);
    return m_heldBefore + (m_held ? Clock::now() - m_heldSince : Clock::duration::zero());
}

SheetDeadline::SheetDeadline(const RunSignal &run, double seconds)
    : m_run(run)
    , m_limit(seconds)
    , m_heldAtStart(run.heldTime())
{
}

bool SheetDeadline::isStopped() const
{
    return m_run.isStopped() || isTimedOut();
}

bool SheetDeadline::isTimedOut() const
{
    if (m_limit.count() <= 0 || m_run.isStopped())
        return false;
    return (Clock::now() - m_start) - (m_run.heldTime() - m_heldAtStart) >= m_limit;
}

}  // namespace thumbnails
