// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/profile.h"
#include "config/settings_folder.h"
#include "core/disk_files.h"
#include "engine/factory_reset.h"
#include "engine/file_list.h"
#include "engine/grab.h"
#include "engine/jobs.h"
#include "engine/orphans.h"
#include "engine/sheet_files.h"
#include "engine/tools.h"
#include "test_videos.h"

#include <QElapsedTimer>
#include <QSemaphore>
#include <QTcpServer>
#include <QTcpSocket>
#include <QThread>

#include <atomic>
#include <filesystem>

// --- Version ------------------------------------------------------------
// test_engine.cpp 4.0.164

// --- Version history ----------------------------------------------------
// v4.0.164: A sheet keeps the exact name of its video, also with two spaces after each other
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The video work: reading a video, its frames, the files in the folders, and a run that is held or cancelled
using namespace Qt::StringLiterals;
using namespace thumbnails;

namespace {

// Serves the files of one folder on this computer only
class WebServer : public QThread {
public:
    explicit WebServer(const QString &folder)
        : m_folder(folder)
    {
        start();
        m_ready.acquire();
    }
    ~WebServer() override
    {
        quit();
        wait();
    }
    QString address() const { return u"http://127.0.0.1:%1/"_s.arg(m_port); }

protected:
    void run() override
    {
        QTcpServer server;
        server.listen(QHostAddress::LocalHost);
        m_port = server.serverPort();
        connect(&server, &QTcpServer::newConnection, &server, [&] {
            QTcpSocket *socket = server.nextPendingConnection();
            connect(socket, &QTcpSocket::disconnected, socket, &QObject::deleteLater);
            connect(socket, &QTcpSocket::readyRead, socket, [this, socket] {
                const QByteArray asked = socket->readAll();
                const QByteArray name = QByteArray::fromPercentEncoding(asked.split(' ').value(1).mid(1).split('?').first());
                const QByteArray whole = TestFolder::read(m_folder + u'/' + QString::fromUtf8(name));
                qsizetype from = 0;
                if (const qsizetype range = asked.toLower().indexOf("range: bytes="); range >= 0)
                    from = asked.mid(range + 13).split('-').first().toLongLong();
                if (whole.isEmpty())
                    socket->write("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
                else
                    socket->write("HTTP/1.1 206 Partial Content\r\nAccept-Ranges: bytes\r\nConnection: close\r\nContent-Range: bytes " + QByteArray::number(from)
                                  + '-' + QByteArray::number(whole.size() - 1) + '/' + QByteArray::number(whole.size()) + "\r\nContent-Length: "
                                  + QByteArray::number(whole.size() - from) + "\r\n\r\n" + whole.mid(from));
                socket->disconnectFromHost();
            });
        });
        m_ready.release();
        exec();
    }

private:
    QString m_folder;
    quint16 m_port = 0;
    QSemaphore m_ready;
};

template <typename Work>
QString refusal(const Work &work)
{
    try {
        work();
    } catch (const PersonError &error) {
        return error.message();
    }
    return {};
}

}  // namespace

class TestEngine : public QObject {
    Q_OBJECT

private slots:
    void theDetailsOfAVideo()
    {
        const VideoInfo plain = probeVideo(Video::file(m_videos.plain), m_signal);
        QCOMPARE(plain.displaySize(), std::pair(64, 36));
        QCOMPARE(plain.durationSeconds, 3.0);
        QCOMPARE(plain.framesPerSecond.value_or(0), 10.0);
        QCOMPARE(probeVideo(Video::file(m_videos.turned), m_signal).displaySize(), std::pair(36, 64));
        const VideoInfo covered = probeVideo(Video::file(m_videos.covered), m_signal);
        QCOMPARE(covered.displaySize(), std::pair(64, 36));  // the video, never its cover
        QVERIFY(probeVideo(Video::file(m_videos.longSound), m_signal).durationSeconds < 2.5);  // the picture ends before the sound
    }

    void aFileThatIsNoVideoFailsWithAReason()
    {
        for (const QString &path : {m_videos.broken, m_videos.notAVideo, m_folder.path(u"nothing here.mp4"_s)})
            QVERIFY(!refusal([&] { probeVideo(Video::file(path), m_signal); }).isEmpty());
    }

    void aFrameHasTheSizeAskedForAndStandsUpright()
    {
        for (const QString &path : {m_videos.plain, m_videos.turned}) {
            const Video video = Video::file(path);
            const VideoInfo info = probeVideo(video, m_signal);
            const Frame frame = grabFrame(video, info, 1.0, info.displayWidth(), info.displayHeight(), m_signal);
            QCOMPARE(frame.rgb.size(), qsizetype(64 * 36 * 3));
            QCOMPARE(frame.width, info.displayWidth());
            QVERIFY(!isSingleColour(frame));
        }
        QVERIFY(isSingleColour({0, 4, 4, QByteArray(48, '\0')}));
    }

    void aVideoByWebAddress()
    {
        const WebServer server(m_folder.path(u"videos"_s));
        const Video video = webAddress(server.address() + u"plain.mp4"_s).value();
        const VideoInfo info = probeVideo(video, m_signal);
        QCOMPARE(info.displaySize(), std::pair(64, 36));
        QCOMPARE(grabFrame(video, info, 1.5, 64, 36, m_signal).rgb.size(), qsizetype(64 * 36 * 3));
        QVERIFY(!refusal([&] { probeVideo(webAddress(server.address() + u"none.mp4"_s).value(), m_signal); }).isEmpty());
    }

    void everyVideoOfAFolderOnce()
    {
        const QString b = m_folder.write(u"list/sub/B.MKV"_s, "x");
        const QString a = m_folder.write(u"list/a.mp4"_s, "x");
        m_folder.write(u"list/readme.txt"_s, "x");
        const QSet<QString> extensions{u".mp4"_s, u".mkv"_s};
        const FileList all = collectVideos({a}, {m_folder.path(u"list"_s), m_folder.path(u"gone"_s)}, true, extensions);
        QCOMPARE(all.videos, (QStringList{a, b}));
        QCOMPARE(all.problems.size(), 1);
        QCOMPARE(collectVideos({}, {m_folder.path(u"list"_s)}, false, extensions).videos, QStringList{a});
    }

    void capitalsCountInTheOrderAsTheSystemSeesThem()
    {
        const QString apple = m_folder.write(u"order/apple.mp4"_s, "x");
        const QString zebra = m_folder.write(u"order/Zebra.mp4"_s, "x");
#ifdef Q_OS_WIN
        const QStringList expected{apple, zebra};
#else
        const QStringList expected{zebra, apple};
#endif
        QCOMPARE(collectVideos({}, {m_folder.path(u"order"_s)}, false, {u".mp4"_s}).videos, expected);
    }

    void aSheetOfAnOlderVersionIsSparedWhenItsVideoIsThere()
    {
        const QString video = m_folder.write(u"spaces/two  spaces\u00A0here.mp4"_s, "x");
        const QString before = m_folder.path(u"spaces/two spaces here.mp4"_s);  // what the sheet says of it
        QVERIFY(!isOrphan(video));
        QVERIFY(!isOrphan(before));
        QVERIFY(isOrphan(m_folder.path(u"spaces/gone.mp4"_s)));
        m_folder.write(u"spaces/another.mp4"_s, "x");
        QVERIFY(QFile::remove(video));
        QVERIFY(isOrphan(video));
        QVERIFY(isOrphan(before));
        m_folder.write(u"spaces/two spaces here.mp4"_s, "x");  // another video: the exact name tells them apart
        QVERIFY(isOrphan(video));
    }

#ifndef Q_OS_WIN
    // The last letter of the names is as Latin 1 has it, which is no UTF-8
    void anOldNameKeepsItsBytes()
    {
        for (const QByteArray &bytes : {QByteArray("caf\xe9.mp4"), QByteArray("\xe9\xe8/\xc3\xa9 \xf0\x9f\x8e\xac\xff"), QByteArray("\xed\xb3\xa9")})
            QCOMPARE(disk::bytesOf(disk::textOf(bytes)), bytes);
        QVERIFY(disk::hasOldLetters(disk::textOf("caf\xe9")));
        QVERIFY(!disk::hasOldLetters(disk::textOf("caf\xc3\xa9 \xf0\x9f\x8e\xac")));
    }

    void videosWithOldNamesAreFound()
    {
        const QString folder = m_folder.path(u"old"_s);
        const QString inner = folder + disk::textOf("/\xe9t\xe9");
        makeFolder(inner);
        const auto gone = qScopeGuard([&folder] { std::filesystem::remove_all(disk::pathOf(folder)); });  // Qt cannot
        const QStringList names{inner + "/a.mp4"_L1, folder + disk::textOf("/caf\xe8.mp4"), folder + disk::textOf("/caf\xe9.mp4")};
        for (const QString &name : names) {
            disk::File file(name);
            QVERIFY(file.open(QIODevice::WriteOnly));
            QCOMPARE(file.write("abc"), 3);
        }
        const FileList list = collectVideos({}, {folder}, true, {u".mp4"_s});
        QCOMPARE(list.problems, QStringList());
        QCOMPARE(QSet<QString>(list.videos.begin(), list.videos.end()), QSet<QString>(names.begin(), names.end()));
        QCOMPARE(collectVideos({names.last()}, {}, false, {}).videos, QStringList{names.last()});
        QCOMPARE(disk::sizeOf(names.last()), 3);
        checkWritable(inner);
        QCOMPARE(entriesOf(inner).files, QStringList{u"a.mp4"_s});
        // A sheet is left over only when its video is really gone
        QVERIFY(!isOrphan(names.last()));
        QVERIFY(!isOrphan(folder + "/caf.mp4"_L1));  // what a sheet of the Python version says of both
        QVERIFY(disk::File(names.last()).removeFromDisk());
        QVERIFY(isOrphan(names.last()));
        QVERIFY(isOrphan(folder + "/gone.mp4"_L1));
        QVERIFY(!isOrphan(folder + u"/caf\uFFFD.mp4"_s));  // its letters are lost
        disk::File missing(names.last());
        QVERIFY(!missing.open(QIODevice::ReadOnly));
        QCOMPARE(reasonOf(missing), u"the file is not there"_s);
    }
#endif

    void aRunGivesEveryVideoAnAnswer()
    {
        const std::vector<Video> videos{Video::file(u"/1"_s), Video::file(u"/2"_s), Video::file(u"/3"_s)};
        QStringList answers;
        runJobs<int>(videos, [](const Video &video) -> int {
            if (video.text() == "/2"_L1)
                throw ToolError(u"it failed"_s);
            return video.text().mid(1).toInt();
        }, 2, m_signal, [&](const JobResult<int> &result) { answers << result.video.text() + (result.value ? QString::number(*result.value) : result.error); });
        answers.sort();
        QCOMPARE(answers, (QStringList{u"/11"_s, u"/2it failed"_s, u"/33"_s}));
    }

    void aHeldRunStandsStillAndACancelledOneEnds()
    {
        RunSignal signal;
        signal.hold();
        std::atomic<int> begun = 0;
        std::atomic<int> cancelled = 0;
        const std::vector<Video> videos(5, Video::file(m_videos.plain));
        std::thread run([&] {
            runJobs<int>(videos, [&](const Video &) {
                ++begun;
                while (true) {
                    signal.checkPoint();
                    QThread::msleep(5);
                }
                return 0;
            }, 2, signal, [&](const JobResult<int> &result) { cancelled += result.cancelled; });
        });
        QThread::msleep(100);
        const int whileHeld = begun;
        signal.goOn();
        const bool started = QTest::qWaitFor([&] { return begun == 2; });
        signal.cancel();
        run.join();
        QCOMPARE(whileHeld, 0);
        QVERIFY(started);
        QCOMPARE(int(cancelled), 2);
    }

    void aCancelStopsARunningTool()
    {
        RunSignal signal;
        std::thread cancel([&] {
            QThread::msleep(200);
            signal.cancel();
        });
        QElapsedTimer clock;
        clock.start();
        bool stopped = false;
        try {
            runTool(u"ffmpeg"_s, {u"-v"_s, u"error"_s, u"-re"_s, u"-f"_s, u"lavfi"_s, u"-i"_s, u"testsrc=duration=30"_s, u"-f"_s, u"null"_s, u"-"_s}, 60, signal);
        } catch (const Cancelled &) {
            stopped = true;
        }
        cancel.join();
        QVERIFY(stopped);
        QVERIFY(clock.elapsed() < 5000);
    }

    void aToolThatTakesTooLongIsStopped()
    {
        QVERIFY(!refusal([&] {
            runTool(u"ffmpeg"_s, {u"-v"_s, u"error"_s, u"-re"_s, u"-f"_s, u"lavfi"_s, u"-i"_s, u"testsrc=duration=30"_s, u"-f"_s, u"null"_s, u"-"_s}, 0.3, m_signal);
        }).isEmpty());
    }

    void aNameIsHeldAndLetGo()
    {
        NamingRules rules;
        rules.numbered = true;
        const QString folder = m_folder.path(u"names"_s);
        makeFolder(folder);
        {
            HeldName first = HeldName::take(folder, u"a"_s, rules);
            const HeldName second = HeldName::take(folder, u"a"_s, rules);
            QCOMPARE(first.path(), folder + u"/a.jpg"_s);
            QVERIFY(second.path() != first.path());
            QVERIFY(QFile::exists(first.path()));
            first.setSaved();
        }
        QCOMPARE(QDir(folder).entryList(QDir::Files), QStringList{u"a.jpg"_s});  // what was not saved leaves nothing behind
    }

    void onlyASheetWhoseVideoIsGoneIsAnOrphan()
    {
        const QString gone = m_folder.write(u"sheets/gone.jpg"_s, "1");
        m_folder.write(u"sheets/here.jpg"_s, "2");
        m_folder.write(u"sheets/other.jpg"_s, "3");
        const SourceReader source = [&](const QString &path) {
            return path.endsWith("gone.jpg"_L1) ? m_folder.path(u"videos/gone.mp4"_s) : path.endsWith("here.jpg"_L1) ? m_videos.plain : QString();
        };
        const DeletedOrphans deleted = deleteOrphans(m_folder.path(u"sheets"_s), source, m_signal);
        QCOMPARE(deleted.deleted, QStringList{gone});
        QCOMPARE(deleted.problems, QStringList());
        QCOMPARE(QDir(m_folder.path(u"sheets"_s)).entryList(QDir::Files), (QStringList{u"here.jpg"_s, u"other.jpg"_s}));
        QVERIFY(!isOrphan(m_folder.path(u"no such disk/x.mp4"_s)) || !QDir(m_folder.path(u"no such disk"_s)).exists());
    }

    void aFactoryResetDeletesTheSettingsOnly()
    {
        const QString folder = settingsFolder();
        saveProfile(Profile(u"One"_s));
        const QString beside = m_folder.write(u"settings/another program/file"_s, "x");
        deleteAllSettings(folder);
        QVERIFY(!QFile::exists(fileOfProfile(u"One"_s)));
        QVERIFY(QFile::exists(beside));
    }

private:
    TestFolder m_folder;
    TestVideos m_videos{m_folder};
    RunSignal m_signal;
};

QTEST_GUILESS_MAIN(TestEngine)
#include "test_engine.moc"
