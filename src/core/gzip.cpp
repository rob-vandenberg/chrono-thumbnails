// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/gzip.h"

#include <zlib.h>

#include <new>

// --- Version ------------------------------------------------------------
// gzip.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

namespace {

constexpr int GzipWindow = 16 + MAX_WBITS;  // a gzip stream, header and all

Bytef *bytes(const QByteArray &data)
{
    return reinterpret_cast<Bytef *>(const_cast<char *>(data.constData()));  // zlib only reads it
}

}  // namespace

QByteArray gzipped(const QByteArray &data)
{
    z_stream stream{};
    if (deflateInit2(&stream, Z_BEST_COMPRESSION, Z_DEFLATED, GzipWindow, 8, Z_DEFAULT_STRATEGY) != Z_OK)
        throw std::bad_alloc();
    QByteArray packed(qsizetype(deflateBound(&stream, uLong(data.size()))), Qt::Uninitialized);
    stream.next_in = bytes(data);
    stream.avail_in = uInt(data.size());
    stream.next_out = reinterpret_cast<Bytef *>(packed.data());
    stream.avail_out = uInt(packed.size());
    deflate(&stream, Z_FINISH);
    packed.truncate(qsizetype(stream.total_out));
    deflateEnd(&stream);
    return packed;
}

QByteArray unpacked(const QByteArray &data, qsizetype most)
{
    z_stream stream{};
    if (inflateInit2(&stream, GzipWindow) != Z_OK)
        return {};
    QByteArray plain(most, Qt::Uninitialized);
    stream.next_in = bytes(data);
    stream.avail_in = uInt(data.size());
    stream.next_out = reinterpret_cast<Bytef *>(plain.data());
    stream.avail_out = uInt(most);
    const int result = inflate(&stream, Z_SYNC_FLUSH);
    plain.truncate(result == Z_OK || result == Z_STREAM_END || result == Z_BUF_ERROR ? qsizetype(stream.total_out) : 0);
    inflateEnd(&stream);
    return plain;
}

}  // namespace thumbnails
