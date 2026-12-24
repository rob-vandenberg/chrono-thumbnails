// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/drawing_pane.h"

#include "chrono/look/scaled_sizes.h"
#include "core/texts.h"
#include "drawing/sheet_plan.h"
#include "ui/language_switch.h"
#include "ui/sheet_sketch.h"

#include <QComboBox>
#include <QHBoxLayout>
#include <QLabel>
#include <QPushButton>
#include <QTimeEdit>
#include <QVBoxLayout>

// --- Version ------------------------------------------------------------
// drawing_pane.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

constexpr int Spacing = 6;
constexpr int LastSecondOfDay = 86'399;  // the length box is a clock

struct Shape {
    const char *name;
    int width;
    int height;
};
constexpr Shape Shapes[] = {{"16:9", 1920, 1080}, {"4:3", 1440, 1080}, {"21:9", 2560, 1080}, {"1:1", 1080, 1080}, {"9:16", 1080, 1920}};

// The details of a video that does not exist
VideoInfo sampleInfo(int seconds, const QString &shape)
{
    constexpr int BitsPerSecond = 8'000'000;
    VideoInfo info;
    info.durationSeconds = std::max(1, seconds);
    for (const Shape &each : Shapes) {
        if (shape == QLatin1StringView(each.name)) {
            info.storedWidth = each.width;
            info.storedHeight = each.height;
        }
    }
    info.framesPerSecond = 25;
    info.videoCodec = u"h264"_s;
    info.audioCodec = u"aac"_s;
    info.bitrate = BitsPerSecond;
    info.fileSize = qint64(info.durationSeconds) * BitsPerSecond / 8;
    return info;
}

// The grid, the size of the sheet, the time between frames and the number of sheets
QString summaryOf(const SheetPlan &plan)
{
    const PlannedSheet &sheet = plan.sheets.front();
    const Grid &grid = sheet.layout.grid;
    const auto [width, height] = sheetSize(grid, sheet.layout.rules);
    QStringList parts;
    parts += sheet.layout.special
                 ? translatedCount("{count} tile", QT_TRANSLATE_N_NOOP("ChronoThumbnails", "{count} tiles"), int(sheet.layout.places().size()))
                 : u"%1 x %2"_s.arg(grid.columns).arg(grid.rows);
    parts += translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{width} x {height} px"),
                        {{"width", QString::number(width)}, {"height", QString::number(height)}});
    const std::vector<double> &positions = sheet.positions;
    if (positions.size() > 1)
        parts += translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "a frame every {time}"),
                            {{"time", shortClock((positions.back() - positions.front()) / double(positions.size() - 1))}});
    const int several = int(std::count_if(plan.sheets.begin(), plan.sheets.end(), [](const PlannedSheet &planned) { return planned.part > 0; }));
    if (several > 0)
        parts += int(plan.sheets.size()) > several
                     ? translatedCount("{count} sheet plus one with all", QT_TRANSLATE_N_NOOP("ChronoThumbnails", "{count} sheets plus one with all"), several)
                     : translatedCount("{count} sheet", QT_TRANSLATE_N_NOOP("ChronoThumbnails", "{count} sheets"), several);
    return parts.join(u", "_s);
}

}  // namespace

DrawingPane::DrawingPane(int seconds, const QString &shape, QWidget *parent)
    : QWidget(parent)
    , m_length(new QTimeEdit)
    , m_shape(new QComboBox)
    , m_sketch(new SheetSketch)
    , m_summary(new QLabel)
    , m_preview(new QPushButton)
    , m_progress(new QLabel)
{
    m_length->setDisplayFormat(u"H:mm:ss"_s);
    m_length->setTime(QTime(0, 0).addSecs(std::clamp(seconds, 1, LastSecondOfDay)));
    for (const Shape &each : Shapes)
        m_shape->addItem(QString::fromLatin1(each.name));
    m_shape->setCurrentIndex(std::max(0, m_shape->findText(shape)));  // a shape this version does not know opens at the first
    m_preview->setAutoDefault(false);
    m_summary->setWordWrap(true);
    m_progress->setWordWrap(true);
    m_progress->setTextFormat(Qt::PlainText);

    auto *sample = new QHBoxLayout;
    chrono::setScaledSpacing(sample, Spacing);
    auto *words = new QLabel;
    sample->addWidget(words);
    sample->addWidget(m_length);
    sample->addWidget(m_shape);
    sample->addStretch();
    auto *previewing = new QHBoxLayout;
    chrono::setScaledSpacing(previewing, Spacing);
    previewing->addWidget(m_preview, 0, Qt::AlignTop);
    previewing->addWidget(m_progress, 1);
    auto *rows = new QVBoxLayout(this);
    rows->setContentsMargins(0, 0, 0, 0);
    chrono::setScaledSpacing(rows, Spacing);
    rows->addLayout(sample);
    rows->addWidget(m_sketch);
    rows->addWidget(m_summary);
    rows->addLayout(previewing);
    rows->addStretch(1);

    showTranslated(this, [this, words] {
        words->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "A video of")));
        m_length->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The length of the video the drawing is made for")));
        m_shape->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The shape of the video the drawing is made for")));
        m_preview->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Preview")));
        m_preview->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Choose a video and make its real sheet with these settings, saved or not")));
    });
    connect(m_length, &QTimeEdit::timeChanged, this, &DrawingPane::sampleChanged);
    connect(m_shape, &QComboBox::currentIndexChanged, this, &DrawingPane::sampleChanged);
    connect(m_preview, &QPushButton::clicked, this, &DrawingPane::previewAsked);
}

int DrawingPane::seconds() const
{
    return QTime(0, 0).secsTo(m_length->time());
}

QString DrawingPane::shape() const
{
    return m_shape->currentText();
}

void DrawingPane::allowPreview(bool allowed)
{
    m_preview->setEnabled(allowed);
}

void DrawingPane::showProgress(const QString &text)
{
    m_progress->setText(text);
}

void DrawingPane::draw(const Profile *profile, bool withTimes)
{
    std::optional<SheetPlan> plan;
    QString summary;
    if (profile) {
        try {
            plan = planForInfo(Video::file(u"Sample video.mp4"_s), sampleInfo(seconds(), shape()), *profile);
            summary = summaryOf(*plan);
        } catch (const PersonError &error) {
            plan.reset();
            summary = translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "No sheet: {error}"), {{"error", error.message()}});
        }
    }
    m_sketch->showPlan(std::move(plan), withTimes);
    m_summary->setText(summary);
}

}  // namespace thumbnails
