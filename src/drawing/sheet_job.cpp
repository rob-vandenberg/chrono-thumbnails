// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "drawing/sheet_job.h"

#include "config/choices.h"
#include "core/disk_files.h"
#include "core/paths.h"
#include "drawing/save_picture.h"
#include "engine/block_values.h"
#include "engine/sheet_rules.h"
#include "engine/tools.h"

#include <QFile>

#include <map>
#include <set>
#include <tuple>

// --- Version ------------------------------------------------------------
// sheet_job.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

// Two sheets share a frame of the same moment and size
using FrameKey = std::tuple<double, int, int>;

FrameKey keyOf(const SheetPlan &plan, const PlannedSheet &sheet, const std::vector<Place> &places, size_t number)
{
    const Place &place = places[size_t(sheet.order[number])];
    int width = std::max(1, int(place.width) - 2 * plan.frameBorder);
    int height = std::max(1, int(place.height) - 2 * plan.frameBorder);
    if (plan.keepShape)
        std::tie(width, height) = fittedSize(plan.info.displayWidth(), plan.info.displayHeight(), width, height);
    return {sheet.positions[number], width, height};
}

// Instead of a frame of one colour, one from a little later, unless that one is of one colour too or cannot be taken (D-024)
Frame substituted(const SheetPlan &plan, const PlannedSheet &sheet, size_t number, const Frame &frame, const StopSignal &signal)
{
    const std::optional<double> position = substitutePosition(sheet.positions, number);
    if (!position)
        return frame;
    if (signal.isStopped())
        throw Cancelled();
    try {
        const Frame other = grabFrame(plan.video, plan.info, *position, frame.width, frame.height, signal);
        return isSingleColour(other) ? frame : other;
    } catch (const ToolError &) {
        return frame;
    }
}

QByteArray blockOf(const SheetPlan &plan, const PlannedSheet &planned, const Sheet &sheet, const FieldValues &program)
{
    if (sheet.marks.empty())
        return {};
    BlockValues profile = profileBlockValues(plan.profile);
    const Grid &grid = planned.layout.grid;  // the one this sheet really has, whatever worked it out
    profile[u"xTiles"_s] = grid.columns;
    profile[u"yTiles"_s] = grid.rows;
    profile[u"tileWidth"_s] = grid.thumbnailWidth;
    profile[u"tileHeight"_s] = grid.thumbnailHeight;
    return makeBlock(videoSource(plan.video), sheet.marks, profile, programBlockValues(program));
}

// The files of one video. Unless they are kept, they go with this object: a video that fails leaves nothing behind.
class VideoFiles {
public:
    VideoFiles(const Video &video, const NamingRules &rules, const FieldValues &program) : m_video(video), m_rules(rules), m_program(program) {}
    VideoFiles(const VideoFiles &) = delete;
    VideoFiles &operator=(const VideoFiles &) = delete;

    ~VideoFiles()
    {
        for (const QString &path : m_kept ? QStringList() : m_result.sheets + m_result.frameFiles)
            disk::File(path).removeFromDisk();
    }

    void saveSheet(const QImage &image, const QString &folder, const QString &base, const QByteArray &block)
    {
        save(image, folder, base, true, block, m_result.sheets);
    }

    void saveFrame(const QImage &image, const QString &folder, const QString &base) { save(image, folder, base, false, {}, m_result.frameFiles); }

    const QStringList &sheets() const { return m_result.sheets; }

    SheetResult kept()
    {
        m_kept = true;
        m_result.notes.removeDuplicates();
        return m_result;
    }

private:
    void save(const QImage &image, const QString &folder, const QString &base, bool scheme, const QByteArray &block, QStringList &saved)
    {
        QString path;
        {
            const QString source = videoSource(m_video);
            HeldName name = HeldName::take(folder, base, m_rules, source, readSource, scheme);
            path = name.path();
            savePicture(image, path, m_program, source, block);
            name.setSaved();
        }
        saved.append(path);
        if (m_program.flag("keep_original_date"_L1) && !m_video.isWeb()) {
            try {
                copyDate(m_video.text(), path);
            } catch (const FileError &error) {
                m_result.notes.append(error.message());  // a share that refuses dates still gets its sheets
            }
        }
    }

    const Video &m_video;
    const NamingRules &m_rules;
    const FieldValues &m_program;
    SheetResult m_result;
    bool m_kept = false;
};

// Named by the planned moments, also when a frame of one colour was replaced by a later one, so that skipping finds them
QStringList frameBases(const SheetPlan &plan, const SheetPlace &place, bool withTime)
{
    QStringList bases;
    for (size_t sheet = 0; sheet < plan.sheets.size(); ++sheet) {
        const std::vector<double> &positions = plan.sheets[sheet].positions;
        for (size_t at = 0; at < positions.size(); ++at)
            bases.append(frameBase(place.bases[qsizetype(sheet)], int(at), withTime ? std::optional(positions[at]) : std::nullopt));
    }
    return bases;
}

// Every frame of the sheet beside it, named after the sheet as it was really saved (D-027)
void saveFrameFiles(const SheetPlan &plan, const PlannedSheet &planned, const std::vector<Frame> &shots, const QString &sheet,
                    const FieldValues &program, const StopSignal &signal, VideoFiles &files)
{
    const Effects effects = effectsOf(plan.profile);
    const bool withTime = program.flag("frame_files_time_in_name"_L1);
    const bool original = program.flag("frame_files_original_size"_L1);
    const std::vector<Place> places = planned.layout.places();
    for (size_t at = 0; at < shots.size(); ++at) {
        signal.checkPoint();
        const Place &place = places[size_t(planned.order[at])];
        Frame shot = shots[at];
        QSize tile(int(place.width), int(place.height));
        if (original) {
            shot = grabFrame(plan.video, plan.info, shot.seconds, plan.info.displayWidth(), plan.info.displayHeight(), signal);
            tile = QSize(shot.width + 2 * plan.frameBorder, shot.height + 2 * plan.frameBorder);
        }
        const QImage image = drawShot(shot, plan.profile, effects, program.flag("frame_files_effects"_L1), program.flag("frame_files_watermark"_L1),
                                      tile, plan.bars());
        files.saveFrame(image, paths::folderOf(sheet),
                        frameBase(paths::stemOf(paths::nameOf(sheet)), int(at), withTime ? std::optional(planned.positions[at]) : std::nullopt));
    }
}

SheetResult skippedResult(const QStringList &found, qsizetype sheets)
{
    return {found.first(sheets), found.sliced(sheets), {}, true};
}

SheetResult madeSheet(const Video &video, const Profile &profile, const FieldValues &program, const StopSignal &signal, const RunStart &started,
                      const Progress &progress)
{
    const NamingRules rules = namingRules(program);
    const QString path = standInPath(video, rules, internetFolder());
    const bool skip = skipExisting(program);
    const bool withFrames = program.flag("frame_files_on"_L1);
    const bool maybeSeveral = severalSheets(profile) && profile.flag("specific_step_on"_L1);  // only the length of the video tells
    if (skip && !withFrames && !maybeSeveral) {  // the place is known without reading the video
        if (const auto found = existingSheets(sheetPlace(path, rules, started, {0}, video.tag()), rules))
            return skippedResult(*found, found->size());
    }
    const SheetPlan plan = planSheets(video, profile, signal);
    const SheetPlace place = sheetPlace(path, rules, started, plan.parts(), video.tag());
    if (skip) {
        SheetPlace all = place;
        if (withFrames)
            all.bases += frameBases(plan, place, program.flag("frame_files_time_in_name"_L1));
        if (const auto found = existingSheets(all, rules))
            return skippedResult(*found, place.bases.size());
    }
    makeFolder(place.folder);
    checkWritable(place.folder);

    VideoFiles files(video, rules, program);
    std::vector<std::vector<Frame>> shots;  // the frame files are saved after every sheet
    size_t number = 0;
    drawSheets(plan, signal, progress, [&](const Sheet &sheet) {
        signal.checkPoint();
        files.saveSheet(sheet.image, place.folder, place.bases[qsizetype(number)], blockOf(plan, plan.sheets[number], sheet, program));
        if (withFrames)
            shots.push_back(sheet.shots);
        ++number;
    });
    for (size_t at = 0; at < shots.size(); ++at)
        saveFrameFiles(plan, plan.sheets[at], shots[at], files.sheets()[qsizetype(at)], program, signal, files);
    return files.kept();
}

}  // namespace

void drawSheets(const SheetPlan &plan, const StopSignal &signal, const Progress &progress, const std::function<void(const Sheet &)> &drawn)
{
    const Effects effects = effectsOf(plan.profile);
    const bool replaceSingleColour = plan.profile.flag("replace_single_colour_frames"_L1);
    std::vector<std::vector<FrameKey>> keys;
    int total = 0;
    for (const PlannedSheet &sheet : plan.sheets) {
        const std::vector<Place> places = sheet.layout.places();
        std::vector<FrameKey> own;
        for (size_t number = 0; number < sheet.positions.size(); ++number)
            own.push_back(keyOf(plan, sheet, places, number));
        total += int(own.size());
        keys.push_back(std::move(own));
    }
    std::map<FrameKey, Frame> taken;
    int done = 0;
    for (size_t index = 0; index < plan.sheets.size(); ++index) {
        const PlannedSheet &planned = plan.sheets[index];
        Sheet sheet;
        sheet.part = planned.part;
        Frames frames(planned.order.size());
        for (size_t number = 0; number < planned.positions.size(); ++number) {
            signal.checkPoint();
            const FrameKey &key = keys[index][number];
            auto found = taken.find(key);
            if (found == taken.end()) {
                const auto [seconds, width, height] = key;
                Frame frame = grabFrame(plan.video, plan.info, seconds, width, height, signal);
                if (replaceSingleColour && isSingleColour(frame))
                    frame = substituted(plan, planned, number, frame, signal);
                found = taken.emplace(key, frame).first;
            }
            frames[size_t(planned.order[number])] = found->second;
            sheet.shots.push_back(found->second);
            if (progress)
                progress(++done, total);
        }
        std::set<FrameKey> later;
        for (size_t next = index + 1; next < keys.size(); ++next)
            later.insert(keys[next].begin(), keys[next].end());
        std::erase_if(taken, [&later](const auto &one) { return !later.contains(one.first); });
        const QString stamp = partStamp(planned.part, plan.lastPart);
        sheet.image = drawSheet(planned.layout, frames, plan.profile, effects, stamp, plan.bars());
        sheet.marks = frameMarks(planned.layout, frames, plan.profile, stamp);
        drawn(sheet);
    }
}

QString internetFolder()
{
    return settingsFolder() + "/Internet"_L1;
}

SheetResult makeSheet(const Video &video, const Profile &profile, const FieldValues &program, const RunSignal &signal, const RunStart &started,
                      const Progress &progress)
{
    const QString limit = program.text("sheet_timeout"_L1);
    const SheetDeadline deadline(signal, limit.toDouble());
    try {
        return madeSheet(video, profile, program, deadline, started, progress);
    } catch (const Cancelled &) {
        if (deadline.isTimedOut())
            throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the sheet took longer than the Longest time for one sheet ({text} seconds, Program), so this video was stopped"),
                                        {{"text", limit}}));
        throw;
    }
}

}  // namespace thumbnails
