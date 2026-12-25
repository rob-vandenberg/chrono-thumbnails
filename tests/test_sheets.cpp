// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/disk_files.h"
#include "core/sheet_block.h"
#include "drawing/combined_picture.h"
#include "drawing/save_picture.h"
#include "drawing/sheet_job.h"
#include "drawing/sheet_plan.h"
#include "engine/file_list.h"
#include "engine/orphans.h"
#include "engine/sheet_files.h"
#include "test_videos.h"

#include <filesystem>

// --- Version ------------------------------------------------------------
// test_sheets.cpp 4.0.164

// --- Version history ----------------------------------------------------
// v4.0.164: A sheet keeps the exact name of its video, also with two spaces after each other
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The sheets as files: their names, what they hold, and what happens when something is in the way
using namespace Qt::StringLiterals;
using namespace thumbnails;

class TestSheets : public QObject {
    Q_OBJECT

private slots:
    void init()
    {
        m_profile = Profile(u"Test"_s);
        m_profile.set(u"sheet_max_width"_s, 400);
        m_profile.set(u"sheet_max_height"_s, 300);
        m_profile.set(u"grid_mode"_s, u"simple"_s);
        m_profile.set(u"simple_tile_width"_s, 150);
        m_profile.set(u"simple_columns"_s, 2);
        m_profile.set(u"simple_rows"_s, 2);
        m_program = FieldValues(FieldValues::Of::Program);
        m_program.set(u"own_folder_on"_s, true);
        m_program.set(u"own_folder"_s, m_folder.path(QString::fromLatin1(QTest::currentTestFunction())));
    }

    void aSheetIsSavedWithItsBlock()
    {
        const SheetResult result = made();
        QCOMPARE(result.notes, QStringList());
        QCOMPARE(result.sheets.size(), 1);
        const QImage picture(result.sheets.first());
        QVERIFY(picture.width() > 100 && picture.width() <= 400 && picture.height() <= 300);
        QCOMPARE(readSource(result.sheets.first()), QDir::toNativeSeparators(m_videos.plain));
        const std::optional<SheetData> block = readBlock(TestFolder::read(result.sheets.first()));
        QVERIFY(block);
        QVERIFY(!block->frames.empty());
    }

    void anExistingSheetIsMadeAgainSkippedOrNumbered()
    {
        const QString first = made().sheets.first();
        QCOMPARE(made().sheets.first(), first);
        m_program.set(u"existing_sheets"_s, u"skip"_s);
        const SheetResult skipped = made();
        QVERIFY(skipped.skipped);
        QCOMPARE(skipped.sheets, QStringList{first});
        m_program.set(u"existing_sheets"_s, u"make_again"_s);
        m_program.set(u"name_taken"_s, u"number_always"_s);
        QVERIFY(made().sheets.first() != first);
    }

    void thePreviewOfOneSheetHasTheStampOfAllOfThem()
    {
        m_profile.set(u"specific_step_on"_s, true);
        m_profile.set(u"specific_step_seconds"_s, 0.25);
        m_profile.set(u"overflow"_s, u"several"_s);
        const RunSignal signal;
        SheetPlan plan = planSheets(Video::file(m_videos.plain), m_profile, signal);
        QVERIFY(plan.sheets.size() >= 3);
        const auto firstOf = [&signal](const SheetPlan &some) {
            QImage first;
            drawSheets(some, signal, [](int, int) {}, [&first](const Sheet &sheet) {
                if (first.isNull())
                    first = sheet.image;
            });
            return first;
        };
        const QImage real = firstOf(plan);
        plan.sheets.erase(plan.sheets.begin() + 1, plan.sheets.end());
        QCOMPARE(firstOf(plan), real);
    }

    void everyFormatCanBeRead()
    {
        for (const QString &format : {u"jpg"_s, u"bmp"_s, u"png"_s, u"tiff"_s}) {
            m_program.set(u"output_format"_s, format);
            const QString path = made().sheets.first();
            QVERIFY2(path.endsWith(u'.' + format), qPrintable(path));
            QVERIFY2(!QImage(path).isNull(), qPrintable(path));
        }
    }

    void aVideoThatFailsLeavesNoFile()
    {
        bool failed = false;
        try {
            makeSheet(Video::file(m_videos.notAVideo), m_profile, m_program, m_signal, RunStart::currentDateTime());
        } catch (const PersonError &) {
            failed = true;
        }
        QVERIFY(failed);
        QCOMPARE(QDir(m_program.text("own_folder"_L1)).entryList(QDir::Files), QStringList());
    }

    void aFolderThatCannotBeMadeGivesAReason()
    {
        m_program.set(u"own_folder"_s, m_folder.write(u"a file"_s, "x") + u"/inside"_s);
        QVERIFY_THROWS_EXCEPTION(PersonError, made());
    }

    void aCancelledSheetLeavesNoFile()
    {
        RunSignal signal;
        bool cancelled = false;
        try {
            makeSheet(Video::file(m_videos.plain), m_profile, m_program, signal, RunStart::currentDateTime(), [&](int, int) { signal.cancel(); });
        } catch (const Cancelled &) {
            cancelled = true;
        }
        QVERIFY(cancelled);
        QCOMPARE(QDir(m_program.text("own_folder"_L1)).entryList(QDir::Files), QStringList());
    }

    void theSheetsInOnePicture()
    {
        const QStringList sheets{made().sheets.first(), makeSheet(Video::file(m_videos.turned), m_profile, m_program, m_signal, RunStart::currentDateTime()).sheets.first()};
        const QStringList combined = combineSheets(sheets, m_program, u"#000000"_s, u"videos"_s, m_signal);
        QCOMPARE(combined.size(), 1);
        const QSize whole = QImage(combined.first()).size();
        QVERIFY(whole.height() >= QImage(sheets[0]).height() + QImage(sheets[1]).height());
    }

    void theExactNameIsInTheSheet()
    {
        const QString video = m_folder.path(u"videos/two  spaces\u00A0and 100%25 .mp4"_s);
        QVERIFY(QFile::copy(m_videos.plain, video));
        for (const QString &format : {u"jpg"_s, u"png"_s}) {
            m_program.set(u"output_format"_s, format);
            const auto sheet = [&] { return makeSheet(Video::file(video), m_profile, m_program, m_signal, RunStart::currentDateTime()).sheets.value(0); };
            const QString path = sheet();
            QCOMPARE(readSource(path), QDir::toNativeSeparators(video));
            QCOMPARE(sheet(), path);  // the same video writes over its own sheet
        }
        QStringList problems;
        const QString own = m_program.text("own_folder"_L1);
        QCOMPARE(orphanPictures(own, readSource, m_signal, problems), QStringList());
        QVERIFY(QFile::remove(video));
        QCOMPARE(orphanPictures(own, readSource, m_signal, problems).size(), 2);
    }

#ifdef Q_OS_UNIX
    void aVideoWithAnOldNameGetsItsSheets()
    {
        const QString folder = m_folder.path(u"names"_s) + disk::textOf("/\xe9t\xe9");  // in Latin 1, which is no UTF-8
        makeFolder(folder);
        const auto gone = qScopeGuard([&] {  // Qt cannot
            for (const QString &made : {folder, m_program.text("own_folder"_L1)})
                std::filesystem::remove_all(disk::pathOf(made));
        });
        const QString video = folder + disk::textOf("/caf\xe9.mp4");
        std::filesystem::copy_file(disk::pathOf(m_videos.plain), disk::pathOf(video));
        const auto sheet = [&] { return makeSheet(Video::file(video), m_profile, m_program, m_signal, RunStart::currentDateTime()); };
        // In the folder of the video, with one picture per frame, and in the person's own folder with the folders of the video
        m_program.set(u"frame_files_on"_s, true);
        QStringList sheets;
        for (const bool isOwnFolder : {false, true}) {
            m_program.set(u"own_folder_on"_s, isOwnFolder);
            m_program.set(u"preserve_folders"_s, isOwnFolder);
            for (const QString &format : {u"jpg"_s, u"png"_s}) {
                m_program.set(u"output_format"_s, format);
                const SheetResult result = sheet();
                QCOMPARE(result.notes, QStringList());
                const QString path = result.sheets.value(0);
                QVERIFY(disk::hasOldLetters(path) && disk::sizeOf(path) > 0);
                QCOMPARE(readSource(path), video);
                QCOMPARE(sheet().sheets.value(0), path);  // the same video writes over its own sheet
                sheets += path;
            }
        }
        QCOMPARE(entriesOf(folder).files.filter(u".saving"_s), QStringList());
        const QStringList together = combineSheets(sheets.first(2), m_program, u"#000000"_s, u"all"_s, m_signal);
        QVERIFY(disk::sizeOf(together.value(0)) > 0);
        // Its sheets are left over only once the video itself is gone
        QStringList problems;
        const QString own = m_program.text("own_folder"_L1);
        QCOMPARE(orphanPictures(own, readSource, m_signal, problems), QStringList());
        QVERIFY(disk::File(video).removeFromDisk());
        const DeletedOrphans deleted = deleteOrphans(own, readSource, m_signal);
        QCOMPARE(deleted.problems, QStringList());
        QVERIFY(deleted.deleted.contains(sheets.last()));
        QVERIFY(!disk::exists(sheets.last()));
    }
#endif

private:
    SheetResult made() const
    {
        return makeSheet(Video::file(m_videos.plain), m_profile, m_program, m_signal, RunStart::currentDateTime());
    }

    TestFolder m_folder;
    TestVideos m_videos{m_folder};
    RunSignal m_signal;
    Profile m_profile;
    FieldValues m_program{FieldValues::Of::Program};
};

QTEST_MAIN(TestSheets)
#include "test_sheets.moc"
