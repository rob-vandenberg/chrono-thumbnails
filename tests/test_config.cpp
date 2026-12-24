// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/profile.h"
#include "config/settings.h"
#include "test_folder.h"

#include <QSaveFile>
#include <QJsonArray>
#include <QJsonDocument>

// --- Version ------------------------------------------------------------
// test_config.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Profiles and settings: what is stored comes back, and a damaged file never stops the program
using namespace Qt::StringLiterals;
using namespace thumbnails;

namespace {

QString asText(const QJsonObject &object)
{
    return QString::fromUtf8(QJsonDocument(object).toJson());
}

}  // namespace

class TestConfig : public QObject {
    Q_OBJECT

private slots:
    void init()
    {
        QDir(settingsFolder()).removeRecursively();
    }

    void theSettingsFolderIsTheTestsOwn()
    {
        QVERIFY(settingsFolder().startsWith(m_folder.path()));
    }

    void aSavedProfileComesBackWithItsUnknownFields()
    {
        Profile profile(u"Wide é"_s);
        profile.set(u"sheet_max_width"_s, 3840);
        profile.set(u"background_colour"_s, u"#102030"_s);
        profile.unknown.insert(u"from_a_newer_version"_s, QJsonArray{1, 2});
        saveProfile(profile);
        const LoadedProfile loaded = loadProfile(u"Wide é"_s);
        QCOMPARE(loaded.problems, QStringList());
        QVERIFY(loaded.profile == profile);
        QCOMPARE(listProfiles(), QStringList{u"Wide é"_s});
    }

    void aValueOfTheWrongKindIsBackAtItsDefault()
    {
        const LoadedProfile loaded = importProfile(asText({{"format", 1}, {"name", "Odd"}, {"values", QJsonObject{{"sheet_max_width", "wide"}, {"margin", 9}}}}),
                                                   u"odd.json"_s);
        QCOMPARE(loaded.profile.name, u"Odd"_s);
        QCOMPARE(loaded.profile.whole("margin"_L1), 9);
        QCOMPARE(loaded.profile.whole("sheet_max_width"_L1), Profile().whole("sheet_max_width"_L1));
        QCOMPARE(loaded.problems, QStringList{u"Odd: Largest sheet width had an unusable value; it is back at its default"_s});
    }

    void aProfileThatCannotBeReadGivesTheDefaults()
    {
        saveProfile(Profile(u"Broken"_s));
        writeText(fileOfProfile(u"Broken"_s), u"not json {"_s);
        const LoadedProfile loaded = loadProfile(u"Broken"_s);
        QCOMPARE(loaded.problems.size(), 1);
        QVERIFY(loaded.profile == Profile(u"Broken"_s));
        QCOMPARE(loadProfile(u"No such profile"_s).problems.size(), 1);
    }

    void theNameOfAnImportedProfile_data()
    {
        QTest::addColumn<QJsonValue>("stored");
        QTest::addColumn<QString>("file");
        QTest::addColumn<QString>("wanted");
        QTest::newRow("no name") << QJsonValue(QJsonValue::Null) << u"From file.json"_s << u"From file"_s;
        QTest::newRow("an empty name") << QJsonValue(u""_s) << u"From file.json"_s << u"From file"_s;
        QTest::newRow("a hidden name") << QJsonValue(u".hidden"_s) << u"x.json"_s << u"x"_s;
        QTest::newRow("a slash") << QJsonValue(u"a/b"_s) << u"x.txt"_s << u"x.txt"_s;
        QTest::newRow("nothing usable") << QJsonValue(7) << u".x.json"_s << u"Imported"_s;
    }

    void theNameOfAnImportedProfile()
    {
        QFETCH(QJsonValue, stored);
        QFETCH(QString, file);
        QFETCH(QString, wanted);
        QCOMPARE(importProfile(asText({{"format", 1}, {"name", stored}, {"values", QJsonObject()}}), file).profile.name, wanted);
    }

    void aFileThatIsNoProfileIsRefused()
    {
        for (const auto &[text, reason] : {std::pair(u"not json {"_s, u"it is not a JSON file"_s), {u"[1, 2]"_s, u"it holds no profile values"_s},
                                           {u"{\"name\": \"x\"}"_s, u"it holds no profile values"_s}, {u"{\"values\": [1]}"_s, u"it holds no profile values"_s},
                                           {u"["_s.repeated(100000), u"it is not a JSON file"_s}}) {
            try {
                importProfile(text, u"bad.json"_s);
                QFAIL("the file was taken");
            } catch (const ProfileFileError &error) {
                QVERIFY2(error.message().endsWith(reason), qPrintable(error.message()));
            }
        }
    }

    void anExportedProfileImportsAsTheSame()
    {
        Profile profile(u"Wide"_s);
        profile.set(u"gap_width"_s, 11);
        const QString path = exportPath(m_folder.path(u"wide"_s));
        QCOMPARE(path, m_folder.path(u"wide.json"_s));
        exportProfile(profile, path);
        QVERIFY(importProfile(readText(path), u"wide.json"_s).profile == profile);
    }

    void renamingAndDeletingAProfile()
    {
        saveProfile(Profile(u"One"_s));
        saveProfile(Profile(u"two"_s));
        renameProfile(u"One"_s, u"one"_s);  // only another case
        QCOMPARE(listProfiles(), (QStringList{u"one"_s, u"two"_s}));
        QVERIFY_THROWS_EXCEPTION(PersonError, renameProfile(u"one"_s, u"two"_s));
        QCOMPARE(listProfiles(), (QStringList{u"one"_s, u"two"_s}));
        deleteProfile(u"one"_s);
        QCOMPARE(listProfiles(), QStringList{u"two"_s});
    }

    void theNamesAProfileCanHave()
    {
        for (const QString &name : {u""_s, u" a"_s, u"a "_s, u".a"_s, u"a/b"_s})
            QVERIFY2(!isValidProfileName(name), qPrintable(name));
        for (const QString &name : {u"a"_s, u"My profile"_s, u"é 日本"_s, u"a.b"_s})
            QVERIFY2(isValidProfileName(name), qPrintable(name));
    }

    void savedSettingsComeBack()
    {
        Settings settings;
        settings.lastFolder = m_folder.path(u"videos"_s);
        settings.includeSubfolders = false;
        settings.lastProfile = u"Wide"_s;
        settings.parallelVideos = 7;
        settings.itemColumns = {1, 2, 3, 4, 5};
        settings.windowPlaces.insert(u"preview"_s, u"AAAA"_s);
        settings.sketchOpen = false;
        settings.sketchWidth = 333;
        settings.shortcuts[u"add_files"_s] = {u"Ctrl+J"_s};
        settings.program.set(u"language"_s, u"nl"_s);
        settings.unknown.insert(u"main_window_geometry"_s, u"BBBB"_s);
        saveSettings(settings);
        const Settings loaded = loadSettings();
        QCOMPARE(loaded.problems, QStringList());
        QVERIFY(loaded == settings);
    }

    void everyFailureOfAFileHasItsOwnReason()
    {
        const auto reasonFor = [](const QString &path, QIODevice::OpenMode mode) {
            QFile file(path);
            return file.open(mode) ? u"opened"_s : reasonOf(file);
        };
        QCOMPARE(reasonFor(m_folder.path(u"gone.txt"_s), QIODevice::ReadOnly), u"the file is not there"_s);
        QCOMPARE(reasonFor(QFileInfo(m_folder.write(u"reasons/a.txt"_s, "x")).path(), QIODevice::WriteOnly), u"it is a folder, not a file"_s);
        const QString locked = m_folder.write(u"reasons/locked.txt"_s, "x");
        QVERIFY(QFile::setPermissions(locked, QFileDevice::ReadOwner));
        QCOMPARE(reasonFor(locked, QIODevice::WriteOnly), u"there is no permission for it"_s);
        QVERIFY(QFile::setPermissions(locked, QFileDevice::ReadOwner | QFileDevice::WriteOwner));
#ifndef Q_OS_WIN
        // A new file in a folder that takes none; Windows keeps no such mark on a folder
        const QString folder = QFileInfo(locked).path();
        QVERIFY(QFile::setPermissions(folder, QFileDevice::ReadOwner | QFileDevice::ExeOwner));
        const QString said = reasonFor(folder + u"/new.txt"_s, QIODevice::WriteOnly);
        QSaveFile saved(folder + u"/new.txt"_s);
        const bool isOpen = saved.open(QIODevice::WriteOnly);
        QVERIFY(QFile::setPermissions(folder, QFileDevice::ReadOwner | QFileDevice::WriteOwner | QFileDevice::ExeOwner));
        QCOMPARE(said, u"there is no permission for it"_s);
        QVERIFY(!isOpen);
        QCOMPARE(reasonOf(saved), u"there is no permission for it"_s);
#endif
    }

    void damagedSettingsGiveTheDefaults()
    {
        for (const QString &text : {u"{"_s, u"[]"_s, u"{\"parallel_videos\": \"many\", \"item_columns\": [1], \"shortcuts\": 5}"_s}) {
            writeText(settingsFile(), text);
            QVERIFY2(loadSettings() == Settings(), qPrintable(text));
        }
        writeText(settingsFile(), u"{\"program\": {\"language\": 5}}"_s);
        QCOMPARE(loadSettings().problems.size(), 1);  // a setting the person chose is told about
    }

    void aReservedKeyOrOneNamedTwiceIsLeftOut()
    {
        const Shortcuts checked = checkedShortcuts(QJsonObject{{"add_files", QJsonArray{"Tab", "Ctrl+J", 5, "Ctrl+J"}}, {"add_folders", QJsonArray()}});
        QCOMPARE(checked.value(u"add_files"_s), QStringList{u"Ctrl+J"_s});
        QCOMPARE(checked.value(u"add_folders"_s), QStringList());
        QCOMPARE(checkedShortcuts(QJsonValue()), defaultShortcuts());
    }

private:
    TestFolder m_folder;
};

QTEST_GUILESS_MAIN(TestConfig)
#include "test_config.moc"
