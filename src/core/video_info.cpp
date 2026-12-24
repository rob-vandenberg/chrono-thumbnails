// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/video_info.h"

#include "core/texts.h"

#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>

#include <algorithm>
#include <cmath>
#include <limits>
#include <numbers>

// --- Version ------------------------------------------------------------
// video_info.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr double OddRotationTolerance = 0.5;  // degrees: a turn this close to a quarter turn is that quarter turn

// A finite number; ffprobe writes most numbers as text
std::optional<double> number(const QJsonValue &value)
{
    bool read = value.isDouble();
    const double result = value.isString() ? value.toString().toDouble(&read) : value.toDouble();
    if (!read || !std::isfinite(result))
        return {};
    return result;
}

std::optional<Ratio> ratio(const QJsonValue &value)
{
    const QString text = value.toString();
    for (const QChar separator : {u':', u'/'}) {
        const qsizetype at = text.indexOf(separator);
        if (at < 0)
            continue;
        const std::optional<double> top = number(text.left(at));
        const std::optional<double> bottom = number(text.mid(at + 1));
        if (!top || !bottom || *top <= 0 || *bottom <= 0)
            return {};
        return Ratio{*top, *bottom};
    }
    return {};
}

// The display matrix counts counterclockwise, the older "rotate" tag clockwise
std::optional<double> degreesClockwise(const QJsonObject &stream)
{
    for (const QJsonValue &sideData : stream["side_data_list"_L1].toArray()) {
        if (const std::optional<double> counterclockwise = number(sideData["rotation"_L1]))
            return -*counterclockwise;
    }
    return number(stream["tags"_L1]["rotate"_L1]);
}

double wholeTurns(double degrees)
{
    const double left = std::fmod(degrees, 360);
    return left < 0 ? left + 360 : left;
}

bool isWhole(const std::optional<double> &value, double least)
{
    return value && *value >= least && *value == std::floor(*value) && *value <= std::numeric_limits<int>::max();
}

std::optional<qint64> amount(const std::optional<double> &value)
{
    if (!value || *value < 0)
        return {};
    return qint64(std::min(*value, 9e18));
}

int pixels(double size)
{
    return int(std::clamp(std::nearbyint(size), 1.0, double(std::numeric_limits<int>::max())));
}

}  // namespace

std::pair<int, int> VideoInfo::displaySize() const
{
    const int width = pixels(storedWidth * pixelAspect.top / pixelAspect.bottom);
    if (oddRotationClockwise) {  // the box around the turned frame
        const double angle = *oddRotationClockwise * std::numbers::pi / 180;
        return {pixels(std::abs(width * std::cos(angle)) + std::abs(storedHeight * std::sin(angle))),
                pixels(std::abs(width * std::sin(angle)) + std::abs(storedHeight * std::cos(angle)))};
    }
    if (rotationClockwise == 90 || rotationClockwise == 270)
        return {storedHeight, width};
    return {width, storedHeight};
}

VideoInfo parseProbeJson(const QByteArray &text)
{
    const QString unreadable = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the file's properties could not be read"));
    QJsonParseError error;
    const QJsonDocument document = QJsonDocument::fromJson(QString::fromUtf8(text).toUtf8(), &error);
    if (error.error != QJsonParseError::NoError)
        throw VideoInfoError(unreadable);
    const QJsonArray streams = document["streams"_L1].toArray();
    const QJsonValue format = document["format"_L1];
    QJsonObject video;
    QJsonObject audio;
    VideoInfo info;
    for (const QJsonValue &value : streams) {
        const QJsonObject stream = value.toObject();
        const QString type = stream["codec_type"_L1].toString();
        if (type == "video"_L1 && video.isEmpty() && stream["disposition"_L1]["attached_pic"_L1].toInt() != 1)
            video = stream;
        if (type == "subtitle"_L1)
            info.hasSubtitles = true;
        if (type != "audio"_L1)
            continue;
        if (audio.isEmpty())
            audio = stream;
        const QString language = stream["tags"_L1]["language"_L1].toString().trimmed();
        if (!language.isEmpty() && language.compare("und"_L1, Qt::CaseInsensitive) != 0)
            info.audioLanguages.append(language);
    }
    if (video.isEmpty())
        throw VideoInfoError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the file holds no video")));
    const std::optional<double> width = number(video["width"_L1]);
    const std::optional<double> height = number(video["height"_L1]);
    if (!isWhole(width, 1) || !isWhole(height, 1))
        throw VideoInfoError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the size of the video could not be read")));
    // The video's own length: the file's may be longer when the sound runs on
    std::optional<double> duration = number(video["duration"_L1]);
    if (!duration || *duration <= 0)
        duration = number(format["duration"_L1]);
    if (!duration || *duration <= 0)
        throw VideoInfoError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the length of the video could not be read")));
    const std::optional<double> index = number(video["index"_L1]);
    if (!isWhole(index, 0))  // the stream ffmpeg is told to take: never a guess
        throw VideoInfoError(unreadable);
    info.durationSeconds = *duration;
    info.streamIndex = int(*index);
    info.storedWidth = int(*width);
    info.storedHeight = int(*height);
    info.pixelAspect = ratio(video["sample_aspect_ratio"_L1]).value_or(Ratio{});
    if (const std::optional<double> degrees = degreesClockwise(video)) {
        const double nearest = std::nearbyint(*degrees / 90) * 90;
        info.rotationClockwise = int(wholeTurns(nearest));
        if (std::abs(*degrees - nearest) > OddRotationTolerance)
            info.oddRotationClockwise = wholeTurns(*degrees);
    }
    std::optional<Ratio> rate = ratio(video["avg_frame_rate"_L1]);
    if (!rate)
        rate = ratio(video["r_frame_rate"_L1]);
    if (rate)
        info.framesPerSecond = rate->value();
    info.videoCodec = video["codec_name"_L1].toString();
    if (audio["codec_name"_L1].isString())
        info.audioCodec = audio["codec_name"_L1].toString();
    info.bitrate = amount(number(format["bit_rate"_L1]));
    info.fileSize = amount(number(format["size"_L1]));
    return info;
}

}  // namespace thumbnails
