// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/web_address.h"

#include "core/paths.h"

#include <QCryptographicHash>
#include <QDir>
#include <QSet>

// --- Version ------------------------------------------------------------
// web_address.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr qsizetype TagDigits = 8;

struct Parts {
    QString scheme;
    QString host;  // with the port and the name of a user, as given
    QString path;
    QString query;
};

std::optional<Parts> split(const QString &address)
{
    const qsizetype colon = address.indexOf("://"_L1);
    if (colon < 1)
        return {};
    Parts parts;
    parts.scheme = address.left(colon).toLower();
    QString rest = address.mid(colon + 3);
    rest.truncate(rest.indexOf(u'#') < 0 ? rest.size() : rest.indexOf(u'#'));
    const qsizetype question = rest.indexOf(u'?');
    if (question >= 0) {
        parts.query = rest.mid(question + 1);
        rest.truncate(question);
    }
    const qsizetype slash = rest.indexOf(u'/');
    parts.host = slash < 0 ? rest : rest.left(slash);
    parts.path = slash < 0 ? QString() : rest.mid(slash);
    if (parts.host.contains(u'[') != parts.host.contains(u']'))
        return {};
    return parts;
}

QString decoded(const QString &text)
{
    const QByteArray bytes = text.toUtf8();
    QByteArray result;
    for (qsizetype at = 0; at < bytes.size(); ++at) {
        bool hex = false;
        const int value = bytes[at] == '%' && at + 2 < bytes.size() ? bytes.mid(at + 1, 2).toInt(&hex, 16) : 0;
        if (hex && bytes[at + 1] != '+' && bytes[at + 1] != '-' && bytes[at + 1] != ' ') {
            result += char(value);
            at += 2;
        } else {
            result += bytes[at];
        }
    }
    return QString::fromUtf8(result);
}

QString withoutLastSlashes(QString text)
{
    while (text.endsWith(u'/'))
        text.chop(1);
    return text;
}

// The host alone: without the name of a user and without the port
QString hostName(const QString &host)
{
    QString name = host.mid(host.lastIndexOf(u'@') + 1).toLower();
    if (name.startsWith(u'['))
        return name.mid(1, name.indexOf(u']') - 1);
    return name.left(name.indexOf(u':') < 0 ? name.size() : name.indexOf(u':'));
}

}  // namespace

Video Video::file(const QString &path)
{
    Video video;
    video.m_text = QDir::fromNativeSeparators(path);
    return video;
}

Video Video::fromText(const QString &text)
{
    return webAddress(text).value_or(file(text));
}

QString Video::shown() const
{
    return m_web ? m_text : QDir::toNativeSeparators(m_text);
}

QString Video::name() const
{
    if (!m_web)
        return paths::nameOf(m_text);
    const Parts parts = split(m_text).value_or(Parts());
    const QString last = decoded(withoutLastSlashes(parts.path).section(u'/', -1));
    if (!last.isEmpty())
        return last;
    const QString host = hostName(parts.host);
    return host.isEmpty() ? parts.host : host;
}

QString Video::safeName() const
{
    QString safe = name();
    if (!m_web)
        return safe;
    for (QChar &character : safe) {
        if (UnsafeInNames.contains(character) || character < u' ')
            character = u'_';
    }
    while (safe.endsWith(u'.') || safe.endsWith(u' '))
        safe.chop(1);
    return safe.isEmpty() ? u"video"_s : safe;
}

QString Video::folder() const
{
    if (!m_web)
        return paths::folderOf(m_text);
    const QString stripped = withoutLastSlashes(m_text);
    return split(stripped).value_or(Parts()).path.isEmpty() ? stripped : stripped.left(stripped.lastIndexOf(u'/'));
}

QString Video::tag() const
{
    if (!m_web || split(m_text).value_or(Parts()).query.isEmpty())
        return {};
    const QByteArray mark = QCryptographicHash::hash(m_text.toUtf8(), QCryptographicHash::Sha1).toHex();
    return " - "_L1 + QString::fromLatin1(mark.left(TagDigits));
}

std::optional<Video> webAddress(const QString &text)
{
    // The network protocols ffmpeg reads a video from
    static const QSet<QString> schemes{u"http"_s, u"https"_s, u"ftp"_s,   u"ftps"_s, u"sftp"_s, u"rtmp"_s,
                                       u"rtmps"_s, u"rtsp"_s, u"rtsps"_s, u"mms"_s,  u"mmsh"_s, u"srt"_s};
    Video video;
    video.m_text = text.trimmed();
    video.m_web = true;
    const std::optional<Parts> parts = split(video.m_text);
    if (!parts || !schemes.contains(parts->scheme) || parts->host.isEmpty())
        return {};
    return video;
}

}  // namespace thumbnails
