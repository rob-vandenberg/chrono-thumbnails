// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QDir>
#include <QFile>
#include <QTemporaryDir>
#include <QTest>

// --- Version ------------------------------------------------------------
// test_folder.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Every test has a settings folder of its own, never the real one
namespace thumbnails {

class TestFolder {
public:
    TestFolder()
    {
        qputenv("XDG_CONFIG_HOME", QFile::encodeName(path(QStringLiteral("settings"))));
        qputenv("APPDATA", QFile::encodeName(path(QStringLiteral("settings"))));
        QDir().mkpath(path(QStringLiteral("settings")));
    }
    QString path(const QString &name = {}) const { return QDir(m_folder.path()).canonicalPath() + (name.isEmpty() ? name : u'/' + name); }
    QString write(const QString &name, const QByteArray &bytes) const
    {
        QDir().mkpath(QFileInfo(path(name)).path());
        QFile file(path(name));
        if (!file.open(QIODevice::WriteOnly) || file.write(bytes) != bytes.size())
            qFatal("the test file %s could not be written", qPrintable(name));
        return path(name);
    }
    static QByteArray read(const QString &path)
    {
        QFile file(path);
        return file.open(QIODevice::ReadOnly) ? file.readAll() : QByteArray();
    }

private:
    QTemporaryDir m_folder;
};

}  // namespace thumbnails
