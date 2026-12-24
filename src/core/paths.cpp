// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/paths.h"

#include <QDir>

// --- Version ------------------------------------------------------------
// paths.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails::paths {

namespace {

constexpr Qt::CaseSensitivity SystemCase =
#ifdef Q_OS_WIN
    Qt::CaseInsensitive;
#else
    Qt::CaseSensitive;
#endif

QString withoutLastSlash(const QString &path)
{
    const qsizetype root = rootOf(path).size();
    QString result = path;
    while (result.size() > root && result.endsWith(u'/'))
        result.chop(1);
    return result;
}

}  // namespace

QString rootOf(const QString &path)
{
#ifdef Q_OS_WIN
    if (path.startsWith(QStringLiteral("//"))) {
        const qsizetype server = path.indexOf(u'/', 2);
        const qsizetype share = server < 0 ? -1 : path.indexOf(u'/', server + 1);
        return share < 0 ? path : path.left(share + 1);
    }
    if (path.size() >= 2 && path[1] == u':')
        return path.left(path.size() > 2 && path[2] == u'/' ? 3 : 2);
#endif
    return path.startsWith(u'/') ? QStringLiteral("/") : QString();
}

QString nameOf(const QString &path)
{
    const QString plain = withoutLastSlash(path);
    return plain.mid(qMax(plain.lastIndexOf(u'/') + 1, rootOf(plain).size()));
}

QString stemOf(const QString &name)
{
    qsizetype first = 0;  // the dots a name begins with belong to the name
    while (first < name.size() && name[first] == u'.')
        ++first;
    const qsizetype dot = name.lastIndexOf(u'.');
    return dot > first ? name.left(dot) : name;
}

QString folderOf(const QString &path)
{
    const QString plain = withoutLastSlash(path);
    const QString root = rootOf(plain);
    const qsizetype slash = plain.lastIndexOf(u'/');
    if (slash < root.size())
        return root.isEmpty() ? QStringLiteral(".") : root;
    return withoutLastSlash(plain.left(slash));
}

bool isAbsolute(const QString &path)
{
#ifdef Q_OS_WIN
    return rootOf(path).endsWith(u'/');
#else
    return path.startsWith(u'/');
#endif
}

QString joined(const QString &folder, const QString &name)
{
    if (folder.isEmpty())
        return name;
    return folder.endsWith(u'/') ? folder + name : folder + u'/' + name;
}

bool isInside(const QString &folder, const QString &outer)
{
    const QString inner = withoutLastSlash(QDir::cleanPath(folder));
    const QString edge = withoutLastSlash(QDir::cleanPath(outer));
    if (inner.compare(edge, SystemCase) == 0)
        return true;
    return inner.startsWith(edge.endsWith(u'/') ? edge : edge + u'/', SystemCase);
}

QStringList partsBelow(const QString &folder, const QString &outer)
{
    if (!isInside(folder, outer))
        return {};
    return QDir::cleanPath(folder).mid(withoutLastSlash(QDir::cleanPath(outer)).size()).split(u'/', Qt::SkipEmptyParts);
}

}  // namespace thumbnails::paths
