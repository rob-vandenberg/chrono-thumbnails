// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/object_stream.h"

#include <QHash>

// --- Version ------------------------------------------------------------
// sheet_block.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The block of data a sheet carries behind its picture (D-028): the video, and the place and moment of every thumbnail.
// The picture ends where it always ended, so every picture viewer shows it as before.
namespace thumbnails {

struct FrameMark {
    qint64 left = 0;
    qint64 top = 0;
    qint64 width = 0;
    qint64 height = 0;
    double seconds = 0;
    bool operator==(const FrameMark &) const = default;
};

struct SheetData {
    QString video;
    std::vector<FrameMark> frames;
};

// The values of the profile and the program under the names the block has for them
using BlockValues = QHash<QString, objects::Value>;

// A colour of the profile; one that cannot be read is black
objects::Value blockColour(const QString &text);
objects::Value blockFont(const QString &name, double size, bool bold);
// The fields the block has, for the values of the profile and of the program
const std::vector<objects::Member> &profileFields();
const std::vector<objects::Member> &programFields();

// The whole block, markers and all, ready to be put behind a picture
QByteArray makeBlock(const QString &video, const std::vector<FrameMark> &frames, const BlockValues &profile, const BlockValues &program);
// Nothing for a picture without a block, or with a damaged one
std::optional<SheetData> readBlock(const QByteArray &picture);

}  // namespace thumbnails
