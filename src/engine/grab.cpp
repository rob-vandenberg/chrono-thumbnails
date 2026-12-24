// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/grab.h"

#include "core/header_text.h"
#include "engine/tools.h"

#include <algorithm>
#include <array>
#include <cmath>

// --- Version ------------------------------------------------------------
// grab.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr int SingleColourTolerance = 24;  // of 255, for red, green and blue each
// The jumps before the position, tried in turn. Keyframes further apart are not normal, and a frame that does not exist then
// fails after a few quick tries
constexpr std::array<qint64, 4> StepsBackMilliseconds{10'000, 20'000, 40'000, 80'000};

QString secondsText(qint64 milliseconds)
{
    return u"%1.%2"_s.arg(milliseconds / 1000).arg(milliseconds % 1000, 3, 10, u'0');
}

// ffmpeg jumps before it opens the decoder, then decodes forward to the frame
QByteArray grabbed(const Video &video, const VideoInfo &info, qint64 jump, qint64 forward, int width, int height, const StopSignal &signal)
{
    QStringList arguments{u"-v"_s, u"error"_s, u"-nostdin"_s};
    QString picture = u"scale=%1:%2"_s.arg(width).arg(height);
    if (info.oddRotationClockwise) {
        // ffmpeg's own turn keeps the size of the frame and cuts off its corners, so the box around it is asked for
        const QString angle = fixedText(*info.oddRotationClockwise, 4) + "*PI/180"_L1;
        arguments << u"-noautorotate"_s;
        picture = u"rotate=%1:ow=rotw(%1):oh=roth(%1):c=black,"_s.arg(angle) + picture;
    }
    arguments << u"-ss"_s << secondsText(jump) << inputOptions(video) << u"-i"_s << inputArgument(video);
    if (forward > 0)
        arguments << u"-ss"_s << secondsText(forward);
    arguments << u"-map"_s << u"0:%1"_s.arg(info.streamIndex) << u"-frames:v"_s << u"1"_s << u"-vf"_s << picture << u"-pix_fmt"_s << u"rgb24"_s
              << u"-f"_s << u"rawvideo"_s << u"-"_s;
    return runTool(u"ffmpeg"_s, arguments, timeLimit(video), signal);
}

}  // namespace

VideoInfo probeVideo(const Video &video, const StopSignal &signal)
{
    const QStringList arguments = QStringList{u"-v"_s, u"error"_s, u"-print_format"_s, u"json"_s, u"-show_format"_s, u"-show_streams"_s}
        + inputOptions(video) + QStringList{inputArgument(video)};
    return parseProbeJson(runTool(u"ffprobe"_s, arguments, timeLimit(video), signal));
}

Frame grabFrame(const Video &video, const VideoInfo &info, double seconds, int width, int height, const StopSignal &signal)
{
    if (width < 1 || height < 1)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "a frame must be at least 1 x 1 pixels, not {width} x {height}"),
                                    {{"width", QString::number(width)}, {"height", QString::number(height)}}));
    const qsizetype expected = qsizetype(width) * height * 3;
    // Rounded down: rounded up, the last position could pass the last frame
    const qint64 position = qint64(std::floor(std::max(0.0, seconds) * 1000));
    QByteArray output = grabbed(video, info, position, 0, width, height, signal);
    qint64 jump = position;
    for (const qint64 back : StepsBackMilliseconds) {
        if (output.size() == expected || jump == 0)
            break;
        jump = std::max<qint64>(0, position - back);
        output = grabbed(video, info, jump, position - jump, width, height, signal);
    }
    if (output.size() != expected)
        throw ToolError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "ffmpeg gave no frame at {position_seconds:.1f} seconds"),
                                   {{"position_seconds:.1f", fixedText(seconds, 1)}}));
    return {seconds, width, height, output};
}

bool isSingleColour(const Frame &frame)
{
    for (int channel = 0; channel < 3; ++channel) {
        uchar least = 255;
        uchar most = 0;
        for (qsizetype at = channel; at < frame.rgb.size(); at += 3) {
            least = std::min(least, uchar(frame.rgb[at]));
            most = std::max(most, uchar(frame.rgb[at]));
        }
        if (most > least && most - least > SingleColourTolerance)
            return false;
    }
    return true;
}

}  // namespace thumbnails
