// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/sheet_run.h"

#include "core/sheet_name.h"
#include "core/texts.h"
#include "drawing/combined_picture.h"
#include "drawing/save_picture.h"
#include "engine/orphans.h"

#include <QDir>
#include <QFileInfo>

// --- Version ------------------------------------------------------------
// sheet_run.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

SheetRun::SheetRun(std::vector<Video> videos, Profile profile, FieldValues program, int parallel, QObject *parent)
    : QObject(parent), m_videos(std::move(videos)), m_profile(std::move(profile)), m_program(std::move(program)), m_parallel(parallel)
{
}

void SheetRun::start()
{
    // In the background, so a slow share never holds up the window
    if (const QString folder = orphanFolder(m_program); !folder.isEmpty())
        clean(folder);
    else
        makeSheets();
}

void SheetRun::takeOver(BackgroundRun *run, void (SheetRun::*next)())
{
    m_run = run;
    if (m_isHeld)
        run->hold();
    connect(run, &BackgroundRun::allDone, this, next);
    run->start();
}

void SheetRun::hold()
{
    m_isHeld = true;
    if (m_run)
        m_run->hold();
}

void SheetRun::goOn()
{
    m_isHeld = false;
    if (m_run)
        m_run->goOn();
}

void SheetRun::cancel()
{
    m_isCancelled = true;
    m_isHeld = false;
    if (m_run)
        m_run->cancel();
}

bool SheetRun::wait(std::chrono::milliseconds time)
{
    return !m_run || m_run->wait(time);
}

void SheetRun::clean(const QString &folder)
{
    emit phaseChanged(Phase::Cleaning);
    const BackgroundRun::Work<DeletedOrphans> work = [](const Video &one, BackgroundRun &run) { return deleteOrphans(one.text(), readSource, run.signal()); };
    takeOver(BackgroundRun::make<DeletedOrphans>({Video::file(folder)}, work, 1, this,
                                                 [this](const JobResult<DeletedOrphans> &result) {
                                                     if (!result.error.isEmpty()) {
                                                         emit told({translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The output folder could not be gone through ({error})"),
                                                                               {{"error", result.error}})});
                                                     } else if (result.value) {
                                                         QStringList lines;
                                                         if (const int count = int(result.value->deleted.size()); count > 0)
                                                             lines += translatedCount("Deleted {count} sheet whose video is gone",
                                                                                      QT_TRANSLATE_N_NOOP("ChronoThumbnails", "Deleted {count} sheets whose video is gone"), count);
                                                         emit told(lines + result.value->problems);
                                                     }
                                                 }),
             &SheetRun::makeSheets);
}

void SheetRun::makeSheets()
{
    if (m_isCancelled) {
        end();
        return;
    }
    emit phaseChanged(Phase::Videos);
    // Tells the videos of this run from those of another, so they share the folder of the run
    const RunStart started = QDateTime::currentDateTime();
    const BackgroundRun::Work<SheetResult> work = [profile = m_profile, program = m_program, started](const Video &one, BackgroundRun &run) {
        return makeSheet(one, profile, program, run.signal(), started,
                         [&run, &one](int done, int total) { emit run.progress(one.text(), done, total); });
    };
    BackgroundRun *run = BackgroundRun::make<SheetResult>(m_videos, work, m_parallel, this, [this](const JobResult<SheetResult> &result) {
        if (result.value)
            m_sheets[result.video.text()] = result.value->sheets;
        emit videoFinished(result);
    });
    connect(run, &BackgroundRun::started, this, &SheetRun::videoStarted);
    connect(run, &BackgroundRun::progress, this, &SheetRun::videoProgress);
    takeOver(run, &SheetRun::combine);
}

void SheetRun::combine()
{
    QStringList sheets;  // in the order of the list
    for (const Video &video : m_videos) {
        if (const auto found = m_sheets.find(video.text()); found != m_sheets.end())
            sheets += found->second;
    }
    if (m_isCancelled || !m_program.flag("combine_on"_L1) || sheets.isEmpty()) {
        end();
        return;
    }
    emit phaseChanged(Phase::Combining);
    const BackgroundRun::Work<QStringList> work = [sheets, program = m_program, background = m_profile.text("background_colour"_L1),
                                                   name = combinedName(m_videos.front(), sheets.front())](const Video &, BackgroundRun &run) {
        return combineSheets(sheets, program, background, name, run.signal());
    };
    takeOver(BackgroundRun::make<QStringList>({Video::file(QFileInfo(sheets.front()).path())}, work, 1, this,
                                              [this](const JobResult<QStringList> &result) {
                                                  if (result.value) {
                                                      QStringList files;
                                                      for (const QString &file : *result.value)
                                                          files += QDir::toNativeSeparators(file);
                                                      emit told({translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Combined picture: {files}"), {{"files", files.join(u", "_s)}})});
                                                  } else if (!result.cancelled) {
                                                      emit told({translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Combine all files into one picture: {error}"),
                                                                            {{"error", result.error}})});
                                                  }
                                              }),
             &SheetRun::end);
}

}  // namespace thumbnails
