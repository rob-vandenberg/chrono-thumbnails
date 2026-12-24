// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/timeline.h"

#include "core/seeded_order.h"
#include "core/texts.h"

#include <QRandomGenerator>

#include <algorithm>
#include <cmath>
#include <numeric>

// --- Version ------------------------------------------------------------
// timeline.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

namespace {

constexpr double Tiny = 1e-9;        // a billionth of a second past the end is still the last frame of the part

// The fields of the intro and the outro as the Moments page calls them
struct PartNames {
    const char *seconds;
    const char *percent;
    const char *oftener;
    const char *rarely;
    const char *each;

    const char *of(Density density) const
    {
        return density == Density::Oftener ? oftener : density == Density::Rarely ? rarely : each;
    }
};
constexpr PartNames IntroNames{QT_TRANSLATE_NOOP("ChronoThumbnails", "Intro, seconds"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Intro, %"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Intro, denser"),
                               QT_TRANSLATE_NOOP("ChronoThumbnails", "Intro, rarer"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Intro, every")};
constexpr PartNames OutroNames{QT_TRANSLATE_NOOP("ChronoThumbnails", "Outro, seconds"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Outro, %"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Outro, denser"),
                               QT_TRANSLATE_NOOP("ChronoThumbnails", "Outro, rarer"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Outro, every")};

void checkDensity(const std::optional<Part> &part, const PartNames &names)
{
    if (!part)
        return;
    checkPart(part->length, translated(names.seconds), translated(names.percent));
    const double factor = part->density == Density::Oftener ? part->oftener
        : part->density == Density::Rarely                  ? part->rarely
                                                            : part->eachSeconds;
    if (!std::isfinite(factor) || factor <= 0)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} must be above 0, not {factor}"),
                                    {{"name", translated(names.of(part->density))}, {"factor", shownNumber(factor)}}));
}

void check(const TimelineRules &rules)
{
    if (rules.stepSeconds && !(std::isfinite(*rules.stepSeconds) && *rules.stepSeconds >= Tiny))
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "with Frames: one every, the seconds must be above 0, not {step_seconds}"),
                                    {{"step_seconds", shownNumber(*rules.stepSeconds)}}));
    if (rules.randomizePercent && !(std::isfinite(*rules.randomizePercent) && *rules.randomizePercent >= 0))
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} must be 0 or more, not {amount}"),
                                    {{"name", translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Move each frame, %"))},
                                     {"amount", shownNumber(*rules.randomizePercent)}}));
    checkDensity(rules.intro, IntroNames);
    checkDensity(rules.outro, OutroNames);
}

void checkCount(std::optional<qint64> count)
{
    if (count && *count < 1)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the number of frames must be at least 1, not {count}"),
                                    {{"count", QString::number(*count)}}));
}

double partLength(const std::optional<Part> &part, double span)
{
    return part ? std::min(std::max(0.0, part->length.secondsOf(span)), span) : 0.0;
}

// Steps through the part between the cuts, one frame after the other
class Walk {
public:
    Walk(double span, double base, const TimelineRules &rules, bool byChance)
        : m_span(span), m_base(base), m_rules(rules), m_byChance(byChance), m_intro(partLength(rules.intro, span)),
          m_outro(partLength(rules.outro, span))
    {
        const double together = m_intro + m_outro;
        if (together > span && span > 0) {  // both are made smaller in proportion
            m_intro *= span / together;
            m_outro *= span / together;
        }
    }

    std::vector<double> positions(std::optional<qint64> count) const
    {
        std::vector<double> found;
        double elapsed = 0;
        while (!count || qint64(found.size()) < *count) {
            const double step = stepAt(elapsed);
            if (found.empty())
                elapsed = m_rules.firstAtStart ? 0.0 : step;
            else if (step <= 0)
                break;  // it would give the same frame again
            else
                elapsed += step;
            // a frame never lands past the end of the part: the places that are left stay background
            if (elapsed > m_span + std::max(Tiny, m_span * Tiny) || qint64(found.size()) >= MostSteps)
                break;
            found.push_back(std::min(elapsed, m_span));
        }
        return found;
    }

private:
    double partStep(const Part &part, double length) const
    {
        if (part.density == Density::Rarely)
            return m_base * part.rarely;
        // Oftener and Each count only with a fixed time step, and for Mosaic only when its grid grows
        if (!m_rules.stepSeconds || (m_rules.specialMatrix && !m_rules.extend))
            return m_base;
        if (part.density == Density::Oftener)
            return m_base / part.oftener;
        return length > 0 ? std::min(part.eachSeconds, length) : part.eachSeconds;
    }

    // The middle gets the frames that a part with fewer frames no longer uses, so the sheet still holds as many
    double middleStep() const
    {
        const double middle = m_span - m_intro - m_outro;
        if (middle <= 0 || m_base <= 0)
            return m_base;
        double frames = m_span / m_base;
        const auto take = [&](const std::optional<Part> &part, double length) {
            if (!part || length <= 0)
                return;
            const double step = partStep(*part, length);
            frames -= step > 0 ? length / step : 0.0;
        };
        take(m_rules.intro, m_intro);
        take(m_rules.outro, m_outro);
        return frames > 0 ? middle / frames : m_base;
    }

    bool hasRarePart() const
    {
        return (m_rules.intro && m_rules.intro->density == Density::Rarely) || (m_rules.outro && m_rules.outro->density == Density::Rarely);
    }

    double stepAt(double elapsed) const
    {
        double step = m_base;
        bool taken = false;
        if (m_rules.intro && m_intro > 0) {
            const double candidate = partStep(*m_rules.intro, m_intro);
            if (elapsed + candidate <= m_intro) {
                step = candidate;
                taken = true;
            }
        }
        if (!taken && m_rules.outro && m_outro > 0) {
            const double candidate = partStep(*m_rules.outro, m_outro);
            if (elapsed + candidate > m_span - m_outro) {
                step = candidate;
                taken = true;
            }
        }
        if (!taken && !m_rules.stepSeconds && hasRarePart() && elapsed >= m_intro)
            step = middleStep();
        if (m_byChance)
            step += step * *m_rules.randomizePercent / 100 * (0.5 - QRandomGenerator::global()->generateDouble());
        return std::max(0.0, std::min(step, m_span));
    }

    double m_span;
    double m_base;
    const TimelineRules &m_rules;
    bool m_byChance;
    double m_intro;
    double m_outro;
};

}  // namespace

double baseStep(double spanSeconds, qint64 count, const TimelineRules &rules)
{
    if (rules.stepSeconds)
        return *rules.stepSeconds;
    checkCount(count);
    const double frames = double(count);
    if (rules.firstAtStart && rules.lastAtEnd)
        return count > 1 ? spanSeconds / (frames - 1) : spanSeconds / (frames + 1);
    if (rules.firstAtStart != rules.lastAtEnd) {
        if (count > 1)
            return spanSeconds / frames;
        return rules.firstAtStart ? 0.0 : spanSeconds;
    }
    return spanSeconds / (frames + 1);
}

qint64 placesNeeded(double durationSeconds, double frameSeconds, const TimelineRules &rules)
{
    check(rules);
    if (!rules.stepSeconds)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "only Frames: one every asks for a number of places")));
    const auto [first, last] = frameSpan(durationSeconds, frameSeconds, rules.cutStart, rules.cutEnd);
    const size_t steps = Walk(last - first, *rules.stepSeconds, rules, false).positions({}).size();
    if (qint64(steps) >= MostSteps)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "with Frames: one every {step_seconds} seconds there are too many frames"),
                                    {{"step_seconds", shownNumber(*rules.stepSeconds)}}));
    return std::max<qint64>(1, qint64(steps));
}

std::vector<double> timelinePositions(double durationSeconds, double frameSeconds, std::optional<qint64> count, const TimelineRules &rules)
{
    checkCount(count);
    check(rules);
    if (!count && !rules.stepSeconds)
        throw ValueError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "only Frames: one every gives the positions without a number of places")));
    const auto [first, last] = frameSpan(durationSeconds, frameSeconds, rules.cutStart, rules.cutEnd);
    const double span = last - first;
    const bool byChance = rules.randomizePercent && *rules.randomizePercent != 0;
    std::vector<double> positions = Walk(span, baseStep(span, count.value_or(1), rules), rules, byChance).positions(count);
    if (rules.stepSeconds) {
        if (positions.empty())
            positions.push_back(0.0);
    } else if (rules.lastAtEnd && !positions.empty()) {
        positions.back() = span;
    }
    for (double &position : positions)
        position += first;
    return positions;
}

std::vector<int> placeOrder(const std::vector<Place> &places, Flow flow, const QString &seed)
{
    std::vector<int> numbers(places.size());
    std::iota(numbers.begin(), numbers.end(), 0);
    std::ranges::stable_sort(numbers, {}, [&](int number) {
        const Place &place = places[size_t(number)];
        return flow == Flow::ColumnByColumn ? std::pair(place.left, place.top) : std::pair(place.top, place.left);
    });
    if (flow == Flow::Shuffle)
        shuffleBySeed(numbers, seed + QStringLiteral("|shuffle"));
    return numbers;
}

std::optional<double> substitutePosition(const std::vector<double> &positions, size_t index)
{
    if (positions.size() < 2)
        return {};
    const double here = positions[index];
    const double neighbour = index + 1 < positions.size() ? positions[index + 1] : positions[index - 1];
    if (neighbour == here)
        return {};
    return (here + neighbour) / 2;
}

}  // namespace thumbnails
