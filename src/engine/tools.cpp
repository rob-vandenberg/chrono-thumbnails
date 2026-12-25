// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/tools.h"

#include "core/disk_files.h"

#include <QCoreApplication>
#include <QDir>
#include <QElapsedTimer>
#include <QFileInfo>
#include <QProcess>
#include <QStandardPaths>

#include <algorithm>
#include <memory>
#include <vector>

#ifdef Q_OS_WIN
#include <windows.h>
#else
#include <unistd.h>
#endif

// --- Version ------------------------------------------------------------
// tools.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr double FileLimitSeconds = 60;
constexpr double WebLimitSeconds = 600;
constexpr char WebStallMicroseconds[] = "30000000";
constexpr int CheckMilliseconds = 50;      // how often a running call looks whether it is to stop
constexpr int KillWaitMilliseconds = 5000;  // how long a stopped program may take to end

QString lastLine(const QByteArray &output)
{
    const QStringList lines = QString::fromUtf8(output).split(u'\n');
    for (auto it = lines.crbegin(); it != lines.crend(); ++it) {
        if (!it->trimmed().isEmpty())
            return it->trimmed();
    }
    return {};
}

}  // namespace

QString toolPath(const QString &name, const QString &programFolder)
{
#ifdef Q_OS_WIN
    const QString file = name + ".exe"_L1;
#else
    const QString file = name;
#endif
    const QString folder = programFolder.isEmpty() ? QCoreApplication::applicationDirPath() : programFolder;
    const QString own = folder + u'/' + file;
    if (QFileInfo(own).isFile())
        return own;
    const QString found = QStandardPaths::findExecutable(name);
    if (found.isEmpty())
        throw ToolError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} is not installed; Chrono Thumbnails needs it to read videos"), {{"name", name}}));
    return found;
}

QByteArray runProgram(const QString &path, const QString &name, const QStringList &arguments, double limitSeconds, const StopSignal &signal)
{
    auto process = std::make_unique<QProcess>();
    process->setStandardInputFile(QProcess::nullDevice());
#ifdef Q_OS_WIN
    // Windows opens a console window for every call of a console program unless told not to
    process->setCreateProcessArgumentsModifier([](QProcess::CreateProcessArguments *call) { call->flags |= CREATE_NO_WINDOW; });
#endif
#ifdef Q_OS_UNIX
    // Qt loses the bytes of a name in the letters of an old system, so the program is then started with the exact ones
    std::vector<QByteArray> exact{disk::bytesOf(path)};
    std::vector<char *> words;
    if (std::ranges::any_of(arguments, disk::hasOldLetters)) {
        for (const QString &argument : arguments)
            exact.push_back(disk::bytesOf(argument));
        for (QByteArray &word : exact)
            words.push_back(word.data());
        words.push_back(nullptr);
        process->setChildProcessModifier([start = words.data()] { ::execv(start[0], start); });
    }
#endif
    QElapsedTimer passed;
    passed.start();
    process->start(path, arguments);
    if (!process->waitForStarted())
        throw ToolError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} could not be started ({value})"), {{"name", name}, {"value", process->errorString()}}));
    while (process->state() != QProcess::NotRunning && !process->waitForFinished(CheckMilliseconds)) {
        const bool stopped = signal.isStopped();
        if (!stopped && double(passed.elapsed()) < limitSeconds * 1000)
            continue;
        process->kill();
        if (!process->waitForFinished(KillWaitMilliseconds))
            process.release();  // stuck in a read the system does not interrupt: waiting for it would hang the run
        if (stopped)
            throw Cancelled();
        throw ToolError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} did not finish within {time_limit_seconds:g} seconds"),
                                   {{"name", name}, {"time_limit_seconds:g", QString::number(limitSeconds)}}));
    }
    if (process->exitStatus() != QProcess::NormalExit || process->exitCode() != 0) {
        const QString reason = lastLine(process->readAllStandardError());
        if (reason.isEmpty())
            throw ToolError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} could not read the file"), {{"name", name}}));
        throw ToolError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} could not read the file: {reason}"), {{"name", name}, {"reason", reason}}));
    }
    return process->readAllStandardOutput();
}

QByteArray runTool(const QString &name, const QStringList &arguments, double limitSeconds, const StopSignal &signal)
{
    return runProgram(toolPath(name), name, arguments, limitSeconds, signal);
}

QString inputArgument(const Video &video)
{
    return video.isWeb() ? video.text() : "file:"_L1 + QDir::toNativeSeparators(QFileInfo(video.text()).absoluteFilePath());
}

QStringList inputOptions(const Video &video)
{
    return video.isWeb() ? QStringList{u"-rw_timeout"_s, QString::fromLatin1(WebStallMicroseconds)} : QStringList();
}

double timeLimit(const Video &video)
{
    return video.isWeb() ? WebLimitSeconds : FileLimitSeconds;
}

}  // namespace thumbnails
