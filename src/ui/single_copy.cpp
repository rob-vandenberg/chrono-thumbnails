// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/single_copy.h"

#include <QDebug>
#include <QLocalServer>
#include <QLocalSocket>
#include <QRegularExpression>
#ifdef Q_OS_WIN
#include <windows.h>
#else
#include <pwd.h>
#include <unistd.h>
#endif

// --- Version ------------------------------------------------------------
// single_copy.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {
constexpr int WaitMilliseconds = 1000;
constexpr char ShowWord[] = "show";
}  // namespace

QString SingleCopy::ownName()
{
    // In the order of the Python version
    QString user;
    for (const char *variable : {"LOGNAME", "USER", "LNAME", "USERNAME"}) {
        if (user.isEmpty())
            user = qEnvironmentVariable(variable);
    }
#ifndef Q_OS_WIN
    if (user.isEmpty()) {
        if (const passwd *entry = getpwuid(getuid()))
            user = QString::fromLocal8Bit(entry->pw_name);
    }
#endif
    static const QRegularExpression unusable(u"[^A-Za-z0-9_.-]"_s);
    user.replace(unusable, u"_"_s);
    return "chrono-thumbnails-"_L1 + (user.isEmpty() ? u"user"_s : user);
}

bool SingleCopy::tellRunning(const QString &name, const QByteArray &token)
{
    QLocalSocket socket;
    socket.connectToServer(name);
    if (!socket.waitForConnected(WaitMilliseconds))
        return false;  // nobody listens, also when a crash left the connection behind
#ifdef Q_OS_WIN
    AllowSetForegroundWindow(ASFW_ANY);  // Windows lets the other one come forward only when this one allows it
#endif
    socket.write(ShowWord + (token.isEmpty() ? QByteArray() : ' ' + token) + '\n');
    socket.waitForBytesWritten(WaitMilliseconds);
    // The running one hangs up when it has read the message
    if (socket.state() == QLocalSocket::ConnectedState)
        socket.waitForDisconnected(WaitMilliseconds);
    return true;
}

SingleCopy::SingleCopy(const QString &name, QObject *parent) : QObject(parent), m_server(new QLocalServer(this))
{
    m_server->setSocketOptions(QLocalServer::UserAccessOption);
    if (!m_server->listen(name)) {
        QLocalServer::removeServer(name);  // left behind by a copy that crashed: nobody answered on it
        if (!m_server->listen(name))       // the program runs on; only a second start no longer finds this one
            qWarning().noquote() << "single copy:" << m_server->errorString();
    }
    connect(m_server, &QLocalServer::newConnection, this, [this] {
        while (QLocalSocket *socket = m_server->nextPendingConnection()) {
            connect(socket, &QLocalSocket::disconnected, this, [this, socket] {
                // "show", and behind it the token when there is one
                emit called(socket->readAll().trimmed().mid(qsizetype(sizeof ShowWord)));
                socket->deleteLater();
            });
            connect(socket, &QLocalSocket::readyRead, socket, [socket] {
                if (socket->bytesAvailable() >= qint64(sizeof ShowWord - 1))
                    socket->disconnectFromServer();
            });
            if (socket->bytesAvailable() >= qint64(sizeof ShowWord - 1))
                socket->disconnectFromServer();
        }
    });
}

bool SingleCopy::isListening() const
{
    return m_server->isListening();
}

}  // namespace thumbnails
