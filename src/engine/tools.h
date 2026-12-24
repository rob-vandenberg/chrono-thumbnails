// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/texts.h"
#include "core/web_address.h"
#include "engine/run_signal.h"

#include <QByteArray>
#include <QStringList>

// --- Version ------------------------------------------------------------
// tools.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Runs ffprobe and ffmpeg, the programs that read the videos (D-011).
namespace thumbnails {

// A call did not give a result; the message is the reason
class ToolError : public PersonError { using PersonError::PersonError; };

// The program's own copy, next to its executable (D-021), else the one on the PATH; throws ToolError when there is none
QString toolPath(const QString &name, const QString &programFolder = {});
// What the program writes, all of it. No shell is involved. It is stopped at once when the signal says so, which throws
// Cancelled, and when its time is over
QByteArray runTool(const QString &name, const QStringList &arguments, double limitSeconds, const StopSignal &signal);
QByteArray runProgram(const QString &path, const QString &name, const QStringList &arguments, double limitSeconds, const StopSignal &signal);

// A file with "file:" before it, so no name is ever read as an option or a protocol; an address exactly as given
QString inputArgument(const Video &video);
// Before the input: a web address that sends nothing for 30 seconds fails that call (D-027)
QStringList inputOptions(const Video &video);
// The time one call may take: a slow server is no broken file
double timeLimit(const Video &video);

}  // namespace thumbnails
