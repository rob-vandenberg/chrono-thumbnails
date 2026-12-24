// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QString>

#include <optional>

// --- Version ------------------------------------------------------------
// web_address.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// A video: a file on this computer, or one by web address that ffprobe and ffmpeg read themselves (D-027).
namespace thumbnails {

class Video {
public:
    Video() = default;
    static Video file(const QString &path);
    // What the item list keeps: a web address, or else a path
    static Video fromText(const QString &text);

    bool isWeb() const { return m_web; }
    // The path with / between its parts, or the address exactly as the person gave it
    const QString &text() const { return m_text; }
    // As it is shown and stored: a path the way the system writes it
    QString shown() const;
    // The name as the header shows it
    QString name() const;
    // The name its sheet is made from: every character a system does not allow in a file name is "_"
    QString safeName() const;
    QString folder() const;
    // For an address with a query a mark of the whole address, so two of them get sheets of their own; else empty
    QString tag() const;

    bool operator==(const Video &) const = default;

private:
    friend std::optional<Video> webAddress(const QString &text);

    QString m_text;
    bool m_web = false;
};

// The address in the text, spaces around it dropped; nothing for another text or a broken address
std::optional<Video> webAddress(const QString &text);

// Characters that a file name may not hold on some system
inline constexpr QStringView UnsafeInNames = u"<>:\"/\\|?*";

}  // namespace thumbnails
