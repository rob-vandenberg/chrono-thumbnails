// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "drawing/sheet_plan.h"

#include "config/choices.h"
#include "engine/sheet_rules.h"

#include <algorithm>

// --- Version ------------------------------------------------------------
// sheet_plan.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

SheetRules rulesOf(const Profile &profile, const QStringList &lines)
{
    SheetRules rules;
    rules.sheetMaxWidth = profile.whole("sheet_max_width"_L1);
    rules.sheetMaxHeight = profile.whole("sheet_max_height"_L1);
    rules.margin = profile.whole("margin"_L1);
    rules.headerHeight = headerHeight(lines, profile);
    rules.gapWidth = profile.whole("gap_width"_L1);
    rules.gapHeight = profile.whole("gap_height"_L1);
    rules.maxSecondsBetweenFrames = profile.number("max_seconds_between_frames"_L1);
    rules.fewestRowsSquare = profile.whole("fewest_rows_square"_L1);
    rules.mostRowsSquare = profile.whole("most_rows_square"_L1);
    rules.extraColumnPercent = profile.number("extra_column_percent"_L1);
    return rules;
}

class Planner {
public:
    Planner(const Video &video, const VideoInfo &info, const Profile &profile)
        : m_info(info)
        , m_profile(profile)
        , m_mode(profile.text("grid_mode"_L1))
        , m_timeline(timelineRules(profile))
        , m_lines(headerLines(video, info, profile))
        , m_rules(rulesOf(profile, m_lines))
        , m_plan{video, info, profile, {}, 0, false}
    {
    }

    SheetPlan made()
    {
        // A fixed time step gives its positions before the grid is known, once, so the grid, the frames and the chance agree
        if (m_timeline.stepSeconds) {
            m_steps = timelinePositions(m_info.durationSeconds, m_info.frameSeconds(), {}, m_timeline);
            if (m_timeline.extend && qint64(m_steps->size()) >= MostSteps)
                throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "with Frames: one every {step_seconds} seconds there are too many frames for When they do not fit: make the grid larger"),
                                            {{"step_seconds", shownNumber(*m_timeline.stepSeconds)}}));
        }
        m_plan.frameBorder = effectsOf(m_profile).whiteBorderPixels;  // a bad value or picture fails here, before any frame
        m_plan.keepShape = m_mode == "simple"_L1 && simpleRules(m_profile).height == TileHeight::Force16To9;
        std::optional<qint64> placesFor;
        if (m_steps && m_timeline.extend)
            placesFor = qint64(m_steps->size());
        const SheetLayout main = layoutOf(placesFor, m_rules);
        if (!addParts(main))
            addMain(main);
        m_plan.lastPart = std::ranges::max(m_plan.parts());
        return m_plan;
    }

private:
    SheetLayout layoutOf(std::optional<qint64> placesFor, const SheetRules &rules) const
    {
        SheetLayout layout{{}, rules, m_lines, {}};
        const auto [width, height] = m_info.displaySize();
        if (m_mode == "simple"_L1) {
            SimpleGridRules simple = simpleRules(m_profile);
            if (placesFor)
                simple = extended(simple, *placesFor);
            else if (m_steps && !m_timeline.extend)
                simple = fewerRows(simple, qint64(m_steps->size()));
            layout.grid = simpleGrid(width, height, simple, rules);
        } else if (m_mode == "special"_L1) {
            layout.special = specialLayout(m_profile);  // it cannot grow: the steps fill its tiles, the rest is left out
            layout.grid = specialGrid(width, height, *layout.special, rules);
        } else {
            const double duration = m_info.durationSeconds;
            const double span = duration - m_timeline.cutStart.secondsOf(duration) - m_timeline.cutEnd.secondsOf(duration);
            layout.grid = automaticGrid(span > 0 ? span : duration, double(width) / height, rules, placesFor);
        }
        const auto [sheetWidth, sheetHeight] = sheetSize(layout.grid, rules);
        sheetPicture(sheetWidth, sheetHeight);  // a sheet this computer cannot hold fails here, before any frame
        return layout;
    }

    void add(int part, const SheetLayout &layout, const std::vector<double> &positions)
    {
        const QString flow = m_profile.text("timeline_flow"_L1);
        const Flow direction = flow == "row_by_row"_L1 ? Flow::RowByRow : flow == "column_by_column"_L1 ? Flow::ColumnByColumn : Flow::Shuffle;
        m_plan.sheets.push_back({part, layout, positions, placeOrder(layout.places(), direction, videoSeed(m_plan.video, m_info.durationSeconds))});
    }

    std::vector<double> steps(size_t from, size_t count) const
    {
        const size_t end = std::min(m_steps->size(), from + count);
        return {m_steps->begin() + std::ptrdiff_t(from), m_steps->begin() + std::ptrdiff_t(end)};
    }

    // Several sheets when the steps do not fit one: a sheet per so many steps, each with a line free for its stamp (D-026)
    bool addParts(const SheetLayout &main)
    {
        if (!severalSheets(m_profile) || !m_steps)
            return false;
        SheetRules rules = m_rules;
        rules.headerHeight += stampBand(m_profile);
        const SheetLayout layout = layoutOf({}, rules);
        const size_t room = layout.places().size();
        if (m_steps->size() <= room)
            return false;
        if (mainSheetToo(m_profile))
            addMain(main);
        int part = 0;
        for (size_t from = 0; from < m_steps->size(); from += room)
            add(++part, layout, steps(from, room));
        return true;
    }

    void addMain(const SheetLayout &main)
    {
        const size_t room = main.places().size();
        add(0, main, m_steps ? steps(0, room) : timelinePositions(m_info.durationSeconds, m_info.frameSeconds(), qint64(room), m_timeline));
    }

    const VideoInfo &m_info;
    const Profile &m_profile;
    QString m_mode;
    TimelineRules m_timeline;
    QStringList m_lines;
    SheetRules m_rules;
    std::optional<std::vector<double>> m_steps;
    SheetPlan m_plan;
};

}  // namespace

std::vector<int> SheetPlan::parts() const
{
    std::vector<int> numbers;
    for (const PlannedSheet &sheet : sheets)
        numbers.push_back(sheet.part);
    return numbers;
}

std::optional<QColor> SheetPlan::bars() const
{
    if (!keepShape || barsInBackground(profile))
        return {};
    return QColor(Qt::black);
}

SheetPlan planSheets(const Video &video, const Profile &profile, const StopSignal &signal)
{
    return planForInfo(video, probeVideo(video, signal), profile);
}

SheetPlan planForInfo(const Video &video, const VideoInfo &info, const Profile &profile)
{
    return Planner(video, info, profile).made();
}

}  // namespace thumbnails
