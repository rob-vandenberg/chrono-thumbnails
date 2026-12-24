// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QByteArray>
#include <QString>
#include <QStringList>

#include <optional>

// --- Version ------------------------------------------------------------
// video_info.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The properties of one video, read from the JSON that ffprobe prints. A file is hostile input: an optional detail that
// cannot be read is left empty, and a video without a size or a length is refused.
namespace thumbnails {

// A ratio as the file gives it, such as 64:45
struct Ratio {
    double top = 1;
    double bottom = 1;

    double value() const { return top / bottom; }
};

struct VideoInfo {
    double durationSeconds = 0;
    int streamIndex = 0;  // the number of the video stream in the file, so a cover picture is never taken for the video
    int storedWidth = 0;  // as the frames are stored, before rotation and pixel shape
    int storedHeight = 0;
    Ratio pixelAspect;
    int rotationClockwise = 0;  // 0, 90, 180 or 270: how far the stored frames turn to stand upright
    std::optional<double> framesPerSecond;
    QString videoCodec;
    std::optional<QString> audioCodec;
    std::optional<qint64> bitrate;
    std::optional<qint64> fileSize;
    bool hasSubtitles = false;
    QStringList audioLanguages;
    std::optional<double> oddRotationClockwise;  // a turn that is no quarter turn: the frame is drawn whole (D-005)

    // The size as a person sees the video: the pixel shape first, then the turn
    std::pair<int, int> displaySize() const;
    int displayWidth() const { return displaySize().first; }
    int displayHeight() const { return displaySize().second; }
    // The time one frame is shown; a tenth of a second when the frame rate is unknown
    double frameSeconds() const { return framesPerSecond ? 1 / *framesPerSecond : 0.1; }
};

// The output of ffprobe -print_format json -show_format -show_streams; throws VideoInfoError
VideoInfo parseProbeJson(const QByteArray &text);

}  // namespace thumbnails
