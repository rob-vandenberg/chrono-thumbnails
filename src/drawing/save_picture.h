// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/field_values.h"

#include <QImage>

// --- Version ------------------------------------------------------------
// save_picture.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// The video a saved picture was made from, read without decoding the picture; empty when it holds none
QString readSource(const QString &path);
// Writes the picture in the File type of the settings, beside its place first and then put there. The source is kept in the
// text of the picture; the block goes behind the whole picture, where no viewer reads (D-028). Throws FileError
void savePicture(const QImage &image, const QString &path, const FieldValues &program, const QString &source = {}, const QByteArray &block = {});

}  // namespace thumbnails
