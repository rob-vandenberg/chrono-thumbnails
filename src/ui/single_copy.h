// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QByteArray>
#include <QObject>
#include <QString>

// --- Version ------------------------------------------------------------
// single_copy.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
class QLocalServer;

namespace thumbnails {

// One Chrono Thumbnails per person (D-019): a later start tells the one that runs to come to the front, and ends. The name of
// the connection is that of the Python version, so the two never run at the same time.
class SingleCopy : public QObject {
    Q_OBJECT

public:
    explicit SingleCopy(const QString &name = ownName(), QObject *parent = nullptr);

    static QString ownName();
    // Tells the copy that runs, with the token that lets it come forward on Wayland; false when none runs
    static bool tellRunning(const QString &name, const QByteArray &token);
    bool isListening() const;

signals:
    void called(const QByteArray &token);

private:
    QLocalServer *m_server;
};

}  // namespace thumbnails
