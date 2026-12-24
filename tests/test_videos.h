// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "test_folder.h"

#include <QProcess>
#include <QStandardPaths>

// --- Version ------------------------------------------------------------
// test_videos.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Small test videos, made by ffmpeg once per test program
namespace thumbnails {

struct TestVideos {
    explicit TestVideos(const TestFolder &folder)
    {
        using namespace Qt::StringLiterals;
        plain = folder.path(u"videos/plain.mp4"_s);
        turned = folder.path(u"videos/turned.mp4"_s);
        covered = folder.path(u"videos/covered.mp4"_s);
        longSound = folder.path(u"videos/long sound.mp4"_s);
        notAVideo = folder.write(u"videos/notes.mp4"_s, "this is not a video\n");
        const QString picture = folder.path(u"cover.png"_s);
        ffmpeg({u"-f"_s, u"lavfi"_s, u"-i"_s, u"testsrc=size=64x36:rate=10:duration=3"_s, u"-pix_fmt"_s, u"yuv420p"_s, plain});
        ffmpeg({u"-display_rotation"_s, u"90"_s, u"-i"_s, plain, u"-c"_s, u"copy"_s, turned});
        ffmpeg({u"-f"_s, u"lavfi"_s, u"-i"_s, u"color=red:size=20x20"_s, u"-frames:v"_s, u"1"_s, picture});
        ffmpeg({u"-i"_s, picture, u"-i"_s, plain, u"-map"_s, u"0"_s, u"-map"_s, u"1"_s, u"-c"_s, u"copy"_s, u"-disposition:0"_s, u"attached_pic"_s, covered});
        ffmpeg({u"-f"_s, u"lavfi"_s, u"-i"_s, u"testsrc=size=64x36:rate=10:duration=2"_s, u"-f"_s, u"lavfi"_s, u"-i"_s, u"sine=duration=5"_s, u"-pix_fmt"_s,
                u"yuv420p"_s, u"-c:a"_s, u"aac"_s, longSound});
        broken = folder.write(u"videos/broken.mp4"_s, TestFolder::read(plain).first(600));
    }

    static void ffmpeg(const QStringList &arguments)
    {
        using namespace Qt::StringLiterals;
        QProcess process;
        process.start(u"ffmpeg"_s, QStringList{u"-v"_s, u"error"_s, u"-nostdin"_s, u"-y"_s} + arguments);
        if (!process.waitForFinished() || process.exitCode() != 0)
            qFatal("ffmpeg: %s", process.readAllStandardError().constData());
    }

    QString plain, turned, covered, longSound, broken, notAVideo;
};

}  // namespace thumbnails
