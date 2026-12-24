// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

// --- Version ------------------------------------------------------------
// object_stream_records.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails::objects {

// The kinds of record of the stream, by the numbers the format gives them
enum Record {
    Header = 0,
    ClassWithId = 1,  // an object of a class told before
    SystemClassRecord = 4,
    ClassRecord = 5,
    ObjectString = 6,
    BinaryArray = 7,
    MemberPrimitive = 8,
    Reference = 9,
    Null = 10,
    End = 11,
    Library = 12,
    NullMultiple256 = 13,  // up to 255 empty places in a row
    NullMultiple = 14,
    ArrayPrimitive = 15,
    ArrayObject = 16,
    ArrayString = 17,
};

}  // namespace thumbnails::objects
