// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "chrono/dialog/c_dialog_box.h"
#include "core/disk_files.h"
#include "test_folder.h"
#include "test_videos.h"
#include "ui/application_setup.h"
#include "ui/field_editor.h"
#include "ui/language_switch.h"
#include "ui/main_window.h"
#include "ui/preferences_window.h"
#include "ui/program_settings.h"
#include "ui/single_copy.h"
#include "ui/small_widgets.h"
#include "ui/window_settings.h"

#include <QDropEvent>
#include <QElapsedTimer>
#include <QMimeData>
#include <QPushButton>
#include <QSplitter>
#include <QTest>
#include <QThread>
#include <QTimer>

#include <atomic>
#include <filesystem>

// --- Version ------------------------------------------------------------
// test_windows.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using namespace thumbnails;

// The windows as a person uses them, in a settings folder of the test's own
class TestWindows : public QObject {
    Q_OBJECT

private slots:
    void initTestCase()
    {
        setUpApplication();
        m_videos = std::make_unique<TestVideos>(m_folder);
    }

    void init()
    {
        Settings values;
        values.program.set(u"own_folder_on"_s, true);
        values.program.set(u"own_folder"_s, m_folder.path(QString::fromLatin1(QTest::currentTestFunction())));
        m_windows = std::make_unique<QSettings>(m_folder.path(u"windows.ini"_s), QSettings::IniFormat);
        m_settings = std::make_unique<ProgramSettings>(values, *m_windows, std::nullopt);
        m_settings->showAll();
        m_window = std::make_unique<MainWindow>(*m_settings);
        m_window->show();
    }

    void cleanup()
    {
        m_window.reset();
        m_settings.reset();
        m_windows.reset();
    }

    void aButtonWorksOnlyWhenItCanDoSomething()
    {
        QVERIFY(!button(u"Start"_s)->isEnabled());
        QVERIFY(!button(u"Export List"_s)->isEnabled());
        QVERIFY(button(u"Add Files"_s)->isEnabled());
        m_window->addVideos({m_videos->plain}, {});
        QVERIFY(button(u"Start"_s)->isEnabled());
        QVERIFY(!button(u"Remove"_s)->isEnabled());
        list()->topLevelItem(0)->setSelected(true);
        QVERIFY(button(u"Remove"_s)->isEnabled());
        button(u"Remove"_s)->click();
        QVERIFY(list()->isEmpty());
    }

    void aVideoIsAddedOnce()
    {
        m_window->addVideos({m_videos->plain, m_videos->covered}, {});
        m_window->addVideos({m_videos->plain}, {});
        QCOMPARE(list()->topLevelItemCount(), 2);
    }

    void aRunMakesTheSheetsAndABadVideoFailsAlone()
    {
        m_window->addVideos({m_videos->broken, m_videos->plain}, {});
        button(u"Start"_s)->click();
        QVERIFY(m_window->isRunning());
        QVERIFY(button(u"Stop"_s)->isEnabled());
        QVERIFY(!button(u"Add Files"_s)->isEnabled());
        QTRY_VERIFY_WITH_TIMEOUT(!m_window->isRunning(), 10000);
        QVERIFY(list()->hasCompleted());
        const QDir made(m_folder.path(u"aRunMakesTheSheetsAndABadVideoFailsAlone"_s));
        QCOMPARE(made.entryList(QDir::Files).size(), 1);
        button(u"Clear Completed"_s)->click();
        QCOMPARE(list()->videos().size(), 1u);
        QCOMPARE(list()->videos().front().text(), m_videos->broken);
    }

    void stopAsksAndContinueLetsTheRunGoOn()
    {
        m_window->addVideos({m_videos->plain, m_videos->covered, m_videos->longSound}, {});
        answerNextQuestion(u"Continue processing"_s);
        button(u"Start"_s)->click();
        button(u"Stop"_s)->click();
        QVERIFY(m_isAnswered);
        QTRY_VERIFY_WITH_TIMEOUT(!m_window->isRunning(), 10000);
        QCOMPARE(QDir(m_folder.path(u"stopAsksAndContinueLetsTheRunGoOn"_s)).entryList(QDir::Files).size(), 3);
    }

    void stopWithYesAbortEndsTheRun()
    {
        m_window->addVideos({m_videos->plain, m_videos->covered}, {});
        answerNextQuestion(u"Yes, abort"_s);
        button(u"Start"_s)->click();
        button(u"Stop"_s)->click();
        QVERIFY(m_isAnswered);
        QTRY_VERIFY_WITH_TIMEOUT(!m_window->isRunning(), 10000);
        QVERIFY(!list()->hasCompleted());
        QVERIFY(button(u"Start"_s)->isEnabled());
    }

    void closingDuringARunAsksTheSameAndContinueKeepsTheWindow()
    {
        m_window->addVideos({m_videos->plain}, {});
        answerNextQuestion(u"Continue processing"_s);
        button(u"Start"_s)->click();
        QVERIFY(!m_window->close());
        QVERIFY(m_window->isVisible());
        QTRY_VERIFY_WITH_TIMEOUT(!m_window->isRunning(), 10000);
        QVERIFY(m_window->close());
    }

    void droppedFilesAreTakenAndOtherFilesLeftOut()
    {
        QMimeData data;
        data.setUrls({QUrl::fromLocalFile(m_videos->plain), QUrl::fromLocalFile(m_folder.write(u"note.txt"_s, "x"))});
        QDragEnterEvent enter(QPoint(20, 20), Qt::CopyAction, &data, Qt::LeftButton, Qt::NoModifier);
        QApplication::sendEvent(m_window.get(), &enter);  // Qt drops only on what was entered
        QVERIFY(enter.isAccepted());
        QDropEvent drop(QPointF(20, 20), Qt::CopyAction, &data, Qt::LeftButton, Qt::NoModifier);
        QApplication::sendEvent(m_window.get(), &drop);
        QCOMPARE(list()->topLevelItemCount(), 1);
    }

    void aListKeepsItsVideos()
    {
        const QString name = m_folder.path(u"list.txt"_s);
        QStringList videos{m_videos->plain};
#ifdef Q_OS_UNIX
        const QString folder = m_folder.path() + disk::textOf("/\xe9t\xe9");  // in Latin 1, which is no UTF-8
        const QString old = folder + disk::textOf("/caf\xe9.mp4");
        std::filesystem::create_directory(disk::pathOf(folder));
        const QString lastFolder = m_settings->values().lastFolder;
        videos += old;
        std::filesystem::copy_file(disk::pathOf(m_videos->plain), disk::pathOf(old));
        const auto gone = qScopeGuard([&folder] { std::filesystem::remove_all(disk::pathOf(folder)); });
        // As a file manager gives it
        QMimeData data;
        data.setUrls({QUrl::fromEncoded("file://" + disk::bytesOf(old).toPercentEncoding("/"))});
        QDragEnterEvent enter(QPoint(20, 20), Qt::CopyAction, &data, Qt::LeftButton, Qt::NoModifier);
        QApplication::sendEvent(m_window.get(), &enter);
        QDropEvent drop(QPointF(20, 20), Qt::CopyAction, &data, Qt::LeftButton, Qt::NoModifier);
        QApplication::sendEvent(m_window.get(), &drop);
        QCOMPARE(list()->topLevelItemCount(), 1);
        QCOMPARE(m_settings->values().lastFolder, lastFolder);  // the windows for files cannot open this one
#endif
        m_window->addVideos({m_videos->plain}, {});
        m_window->exportListTo(name);
        while (!list()->isEmpty()) {
            list()->selectAll();
            button(u"Remove"_s)->click();
        }
        m_window->importListFrom(name);
        QStringList back;
        for (const Video &video : list()->videos())
            back += video.text();
        back.sort();
        videos.sort();
        QCOMPARE(back, videos);
        QVERIFY(!m_window->grab().isNull());
    }

    void sortWalksThroughUpDownAndOff()
    {
        m_window->addVideos({m_videos->plain}, {});
        m_window->addVideos({m_videos->covered}, {});
        QPushButton *name = buttonStarting(u"Name"_s);
        const auto first = [this] { return list()->videos().front().text(); };
        name->click();
        QCOMPARE(first(), m_videos->covered);
        name->click();
        QCOMPARE(first(), m_videos->plain);
        QVERIFY(name->isChecked());
        name->click();
        QCOMPARE(first(), m_videos->plain);
        QVERIFY(!name->isChecked());
    }

    void everyPreferencesPageOpensAndSettles()
    {
        PreferencesWindow *preferences = m_window->showPreferences(false);
        for (int page = 0; page < preferences->sectionCount(); ++page) {
            preferences->setCurrentSection(page);
            // A page that keeps asking for itself never comes back from here
            QCoreApplication::processEvents(QEventLoop::AllEvents, 1000);
            QVERIFY(!preferences->grab().isNull());
        }
        QCOMPARE(preferences->windowTitle(), u"Chrono Thumbnails - Preferences"_s);
        preferences->closeWithoutAsking();
    }

    void aColourButtonStopsPaintingItself()
    {
        ColourButton colour;
        colour.setColour(u"#336699"_s);
        colour.show();
        const QString look = colour.styleSheet();
        QElapsedTimer time;
        time.start();
        QCoreApplication::processEvents(QEventLoop::AllEvents, 1000);
        QVERIFY(time.elapsed() < 900);
        QCOMPARE(colour.styleSheet(), look);
    }

    void aChangeOfLanguageShowsAtOnce()
    {
        showLanguage(u"nl"_s);
        QTRY_VERIFY(button(u"Voorkeuren"_s));
        showLanguage(u"en_US"_s);
        QTRY_VERIFY(button(u"Preferences"_s));
    }

    void aDefaultProfileThatCannotBeSavedIsTold()
    {
        m_window.reset();
        const QString folder = profileFolder();
        const QString aside = folder + u" aside"_s;
        const bool wasThere = QDir().rename(folder, aside);
        const auto putBack = qScopeGuard([&] {
            QFile::remove(folder);
            if (wasThere)
                QDir().rename(aside, folder);
        });
        QFile inTheWay(folder);  // a file where the folder must come
        QVERIFY(inTheWay.open(QIODevice::WriteOnly));
        inTheWay.close();
        m_window = std::make_unique<MainWindow>(*m_settings);
        m_window->show();
        const QList<QLabel *> labels = m_window->findChildren<QLabel *>();
        QVERIFY(std::any_of(labels.begin(), labels.end(),
                            [](const QLabel *label) { return label->isVisible() && label->text().startsWith(u"The default profile could not be saved"_s); }));
        m_window.reset();
    }

    void theRowsOfTheListFollowTheLanguage()
    {
        VideoList *rows = list();
        const Video video = Video::file(m_videos->plain);
        rows->add({video});
        rows->showLength(video.text(), std::nullopt, u"why"_s);
        rows->showDone(video.text(), true, {u"a.jpg"_s}, {});
        const auto words = [rows] {
            const QTreeWidgetItem *row = rows->topLevelItem(0);
            return QStringList{row->text(1), row->text(3), row->toolTip(3), row->toolTip(4)};
        };
        const QStringList english = words();
        showLanguage(u"nl"_s);
        QTRY_VERIFY(words()[3] != english[3]);
        for (int at = 0; at < 4; ++at)
            QVERIFY2(words()[at] != english[at], qPrintable(english[at]));
        showLanguage(u"en_US"_s);
        QTRY_COMPARE(words(), english);
    }

    void aGreyFieldSaysWhyInTheNewLanguageToo()
    {
        const Field *field = nullptr;
        for (const Field &each : allFields()) {
            if (each.key == "simple_columns"_L1)
                field = &each;
        }
        QVERIFY(field);
        FieldEditor editor(*field, {[](const char *) { return FieldValue(2); }, [](const QString &, const FieldValue &) {}}, nullptr);
        const std::unique_ptr<QWidget> widget(editor.widget());  // gone before the editor, as in a window
        const char *reason = "Only with a fixed tile height";
        editor.setIdle(reason);
        const auto said = [&editor] { return editor.widget()->toolTip(); };
        QVERIFY(said().startsWith(translated(reason)));
        const QString english = said();
        showLanguage(u"nl"_s);
        QTRY_VERIFY(said() != english);
        QVERIFY(said().startsWith(translated(reason)));
        showLanguage(u"en_US"_s);
        QTRY_COMPARE(said(), english);
    }

    void theDrawingIsAsWideOnEveryPageAndEveryTime()
    {
        PreferencesWindow *preferences = m_window->showPreferences(false);
        QTest::qWait(200);
        const int page = preferences->currentSection() + 2;  // the first page of the profile, under Profiles
        preferences->setCurrentSection(page);
        QTest::qWait(100);
        const auto widths = [preferences] {
            for (const auto *splitter : preferences->findChildren<QSplitter *>()) {
                if (splitter->isVisible() && splitter->sizes().size() == 2)
                    return QList<int>{preferences->width(), splitter->sizes().at(1)};
            }
            return QList<int>();
        };
        const QList<int> first = widths();
        QCOMPARE(first.size(), 2);
        if (preferences->screen()->availableGeometry().width() >= 1920)
            QCOMPARE(first[1], 320);  // on a small screen the page keeps its room
        for (const int to : {page + 1, page, 0, page, page + 2}) {
            preferences->setCurrentSection(to);
            QTest::qWait(100);
            if (to != 0)
                QCOMPARE(widths(), first);
        }
        preferences->close();
    }

    void theDrawingHasItsWidthWhenPreferencesOpensOnItsPage()
    {
        PreferencesWindow *preferences = m_window->showPreferences(true);
        QTest::qWait(200);
        const int page = preferences->currentSection();
        const auto width = [preferences] {
            for (const auto *splitter : preferences->findChildren<QSplitter *>()) {
                if (splitter->isVisible() && splitter->sizes().size() == 2)
                    return splitter->sizes().at(1);
            }
            return 0;
        };
        const int first = width();
        QVERIFY(first > 0);
        if (preferences->screen()->availableGeometry().width() >= 1920)
            QCOMPARE(first, 320);
        preferences->setCurrentSection(0);
        QTest::qWait(100);
        preferences->setCurrentSection(page);
        QTest::qWait(100);
        QCOMPARE(width(), first);
        preferences->close();
    }

    void everyLanguageIsInTheProgram_data()
    {
        QTest::addColumn<QString>("code");
        for (const char *code : {"da", "de", "en_GB", "es", "fi", "fr", "it", "ja", "nb", "nl", "pt_PT", "sv"})
            QTest::newRow(code) << QString::fromLatin1(code);
    }

    void everyLanguageIsInTheProgram()
    {
        QFETCH(QString, code);
        QVERIFY(QFile::exists(u":/i18n/chrono-thumbnails_"_s + code + u".qm"_s));
        QVERIFY(QFile::exists(u":/i18n/chrono-cpp-library_"_s + code + u".qm"_s));
        QCOMPARE(QFile::exists(u":/i18n/qtbase_"_s + code + u".qm"_s), !code.startsWith(u"en"_s));
    }

    void everyChoiceForUpdatesIsKeptByTheWordTheSettingsHave()
    {
        const std::optional<Field> field = [] {
            for (const Field &each : allFields()) {
                if (each.key == "update_check"_L1)
                    return std::optional(each);
            }
            return std::optional<Field>();
        }();
        QVERIFY(field);
        QSet<CUpdateCheck::HowOften> seen;
        for (const Choice &choice : field->choices) {
            const QString word = QString::fromLatin1(choice.value);
            QCOMPARE(wordOf(howOftenOf(word)), word);
            seen += howOftenOf(word);
        }
        QCOMPARE(seen.size(), 5);
        QCOMPARE(howOftenOf(u"off"_s), CUpdateCheck::HowOften::Never);
    }

    void qtGetsTheSwitchThatKeepsMenusOffTheKeyboard()
    {
        char program[] = "chrono-thumbnails";
        char dark[] = "--dark";
        char *given[] = {program, dark, nullptr};
        const std::vector<char *> forQt = argumentsForQt(2, given);
        QCOMPARE(forQt.size(), 4u);
        QCOMPARE(QByteArray(forQt[2]), QByteArray("-nograb"));
        QVERIFY(!forQt[3]);
        QVERIFY(!ownArguments(2, given).contains(u"-nograb"_s));
    }

    void aSecondStartCallsTheCopyThatRuns()
    {
        const QString name = u"chrono-thumbnails-test-"_s + QString::number(QCoreApplication::applicationPid());
        QVERIFY(!SingleCopy::tellRunning(name, {}));
        const SingleCopy copy(name);
        QVERIFY(copy.isListening());
        QByteArray heard;
        connect(&copy, &SingleCopy::called, this, [&heard](const QByteArray &token) { heard = token; });
        // The second start is another process, so here another thread: on Windows it waits until its words are read
        std::atomic_bool isTold = false;
        const std::unique_ptr<QThread> second(QThread::create([&] { isTold = SingleCopy::tellRunning(name, "token"); }));
        second->start();
        QTRY_COMPARE(heard, QByteArray("token"));
        QTRY_VERIFY(second->isFinished());
        QVERIFY(isTold);
    }

private:
    VideoList *list() const { return m_window->findChild<VideoList *>(); }
    QPushButton *buttonStarting(const QString &text) const
    {
        for (QPushButton *each : m_window->findChildren<QPushButton *>()) {
            if (each->text().startsWith(text))
                return each;
        }
        return nullptr;
    }
    QPushButton *button(const QString &text) const
    {
        for (QPushButton *each : m_window->findChildren<QPushButton *>()) {
            if (each->text() == text)
                return each;
        }
        return nullptr;
    }
    // Presses this button of the question that opens next
    void answerNextQuestion(const QString &text)
    {
        m_isAnswered = false;
        auto *look = new QTimer(m_window.get());
        connect(look, &QTimer::timeout, this, [this, look, text] {
            for (QWidget *each : QApplication::topLevelWidgets()) {
                auto *question = qobject_cast<CDialogBox *>(each);
                if (!question || !question->isVisible())
                    continue;
                for (QPushButton *answer : question->findChildren<QPushButton *>()) {
                    if (answer->text() == text) {
                        look->stop();
                        m_isAnswered = true;
                        answer->click();
                        return;
                    }
                }
            }
        });
        look->start(20);
    }

    TestFolder m_folder;
    std::unique_ptr<TestVideos> m_videos;
    std::unique_ptr<QSettings> m_windows;
    std::unique_ptr<ProgramSettings> m_settings;
    std::unique_ptr<MainWindow> m_window;
    bool m_isAnswered = false;
};

QTEST_MAIN(TestWindows)
#include "test_windows.moc"
