// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/field_page.h"

#include "chrono/look/program_scale.h"
#include "chrono/look/scaled_sizes.h"
#include "chrono/sections_window/c_settings_section.h"
#include "config/applies.h"
#include "core/texts.h"
#include "ui/language_switch.h"
#include "ui/small_widgets.h"

#include <QHBoxLayout>
#include <QLabel>
#include <QRadioButton>
#include <QSet>
#include <QStyle>

// --- Version ------------------------------------------------------------
// field_page.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using chrono::scaledSize;
using chrono::whenScaled;

namespace thumbnails {

namespace {

// Groups as a page of the Preferences window has them, without being one of its sections
class GroupsHolder : public CSettingsSection {
public:
    using CSettingsSection::CSettingsSection;
    QString title() const override { return {}; }
    void restoreDefaults() override {}
    bool hasChanges() const override { return false; }
    void save() override {}
    void revert() override {}
};

constexpr int LineSpacing = 6;
constexpr int Indent = 24;
constexpr int BetweenGroups = 18;
constexpr int PageWidth = 515;    // a page is never narrower, at 100 %
constexpr int InsideFrame = 12;   // of a group

// Fields on the line of the field before them
bool isBeside(const QString &key)
{
    static const QSet<QString> keys{
        u"sheet_max_height"_s, u"gap_height"_s, u"most_rows_square"_s, u"simple_rows"_s, u"header_colour"_s, u"white_border_px"_s,
        u"outline_colour"_s, u"outline_px"_s, u"shadow_colour"_s, u"shadow_contour"_s, u"shadow_offset"_s, u"cut_corners_template"_s,
        u"time_corner"_s, u"time_contour_colour"_s, u"time_contour"_s, u"outside_border_colour"_s, u"background_image"_s,
        u"watermark_image"_s, u"watermark_opacity"_s, u"cut_start_percent"_s, u"cut_start_seconds"_s, u"cut_start_unit"_s,
        u"cut_end_percent"_s, u"cut_end_seconds"_s, u"cut_end_unit"_s, u"randomize_percent"_s, u"intro_percent"_s, u"intro_seconds"_s,
        u"intro_unit"_s, u"intro_oftener"_s, u"intro_rarely"_s, u"intro_every_seconds"_s, u"outro_percent"_s, u"outro_seconds"_s,
        u"outro_unit"_s, u"outro_oftener"_s, u"outro_rarely"_s, u"outro_every_seconds"_s, u"special_slot_2"_s, u"special_slot_3"_s,
        u"custom_suffix"_s, u"jpeg_quality"_s, u"frame_files_watermark"_s, u"frame_files_time_in_name"_s, u"combine_pack"_s};
    return keys.contains(key);
}

// Lines that belong to the switch above them start further in
bool isIndented(const QString &key)
{
    static const QSet<QString> keys{u"preserve_folders"_s, u"delete_orphans"_s, u"frame_files_effects"_s, u"frame_files_original_size"_s,
                                    u"combine_horizontally"_s, u"shadow_opacity"_s};
    return keys.contains(key);
}

struct Answer {
    const char *choice;
    const char *answer;
};

// A field on the line of one answer of the choice before it
std::optional<Answer> answerOf(const QString &key)
{
    if (key == "bars_in"_L1)
        return Answer{"tile_height", "force_16_9"};
    if (key == "simple_tile_height"_L1)
        return Answer{"tile_height", "fixed"};
    if (key == "specific_step_seconds"_L1)
        return Answer{"specific_step_on", "on"};
    if (key == "own_folder"_L1)
        return Answer{"own_folder_on", "on"};
    return {};
}

struct OnlyWhen {
    const char *choice;
    const char *answer;
    const char *field;
};

// The field that belongs to each answer of a choice: the others are not there at all (D-018)
constexpr OnlyWhen FieldsOfAnswers[] = {
    {"cut_start_unit", "percent", "cut_start_percent"},   {"cut_start_unit", "seconds", "cut_start_seconds"},
    {"cut_end_unit", "percent", "cut_end_percent"},       {"cut_end_unit", "seconds", "cut_end_seconds"},
    {"intro_unit", "percent", "intro_percent"},           {"intro_unit", "seconds", "intro_seconds"},
    {"outro_unit", "percent", "outro_percent"},           {"outro_unit", "seconds", "outro_seconds"},
    {"intro_density", "oftener", "intro_oftener"},        {"intro_density", "rarely", "intro_rarely"},
    {"intro_density", "each", "intro_every_seconds"},     {"outro_density", "oftener", "outro_oftener"},
    {"outro_density", "rarely", "outro_rarely"},          {"outro_density", "each", "outro_every_seconds"},
};

struct TypeGroup {
    const char *answer;
    const char *title;
};
constexpr TypeGroup TypeGroups[] = {{"automatic", "Automatic"}, {"simple", "Fixed"}, {"special", "Mosaic"}};

bool isUntitled(const QString &title)
{
    return title == "Type"_L1 || title == "Header font"_L1;
}

struct PlacedAnswers {
    AnswersOfLabel *answers;
    QHBoxLayout *line;
};

// Each label's answers stand right behind it, unless the line would be wider than a page of the least width: then below it.
// Judged at a change of language or scale only, so nothing moves under the mouse while the window is resized
void placeAnswers(QWidget *page, const std::vector<PlacedAnswers> &placed)
{
    const int scrollBar = page->style()->pixelMetric(QStyle::PM_ScrollBarExtent, nullptr, page);
    const int room = scaledSize(PageWidth) - scrollBar - 2 * scaledSize(InsideFrame);
    for (const auto &[answers, line] : placed) {
        for (QLayout *layout : answers->findChildren<QLayout *>())
            layout->invalidate();
        line->invalidate();
        answers->put(line->sizeHint().width() - answers->sizeHint().width() + answers->widthBeside() > room);
    }
}

}  // namespace

FieldPage::FieldPage(const char *page, FieldAccess access, QWidget *parent) : QWidget(parent), m_page(page), m_access(std::move(access))
{
    auto *column = new QVBoxLayout(this);
    column->setContentsMargins(0, 0, 0, 0);
    column->setSpacing(0);
    QStringList titles;
    for (const Field &field : allFields()) {
        if (qstrcmp(field.page, page) == 0 && !titles.contains(QLatin1StringView(field.group)))
            titles += QString::fromLatin1(field.group);
    }
    const auto addSection = [this, column](const QStringList &groups) {
        auto *section = new GroupsHolder(this);
        section->setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Preferred);
        addGroups(section, groups);
        column->addWidget(section);
        return section;
    };
    // The group of the chosen layout type stands under the others, so nothing above it moves (D-029)
    QStringList common = titles;
    for (const TypeGroup &type : TypeGroups)
        common.removeAll(QLatin1StringView(type.title));
    addSection(common);
    for (const TypeGroup &type : TypeGroups) {
        if (!titles.contains(QLatin1StringView(type.title)))
            continue;
        QWidget *section = addSection({QString::fromLatin1(type.title)});
        chrono::setScaledMargins(section, QMargins(0, BetweenGroups, 0, 0));
        m_types.emplace(QString::fromLatin1(type.answer), section);
    }
    column->addStretch(1);
    showValues();
}

void FieldPage::addGroups(CSettingsSection *section, const QStringList &titles)
{
    for (const QString &title : titles) {
        QVBoxLayout *lines = section->addGroup(QString());
        const int at = section->groupCount() - 1;
        if (isUntitled(title)) {
            section->hideGroupHeading(at);
        } else {
            QLabel *heading = section->groupHeading(at);
            showTranslated(heading, [heading, title] { heading->setText(translated(title.toLatin1().constData())); });
        }
        fill(lines, title);
    }
}

void FieldPage::fill(QVBoxLayout *lines, const QString &title)
{
    QHBoxLayout *line = nullptr;
    std::vector<PlacedAnswers> placed;
    for (const Field &field : allFields()) {
        if (qstrcmp(field.page, m_page) != 0 || title != QLatin1StringView(field.group) || !field.shown)
            continue;
        const QString key = field.keyText();
        auto *editor = new FieldEditor(field, m_access, this);
        m_editors.emplace(key, editor);

        QHBoxLayout *target = nullptr;
        if (const std::optional<Answer> answer = answerOf(key)) {
            target = m_editors.at(QString::fromLatin1(answer->choice))->lineOf(QString::fromLatin1(answer->answer));
        } else if (!line || !isBeside(key)) {
            if (line)
                line->addStretch();
            line = new QHBoxLayout;
            chrono::setScaledSpacing(line, LineSpacing);
            if (isIndented(key))
                chrono::addScaledSpacing(line, Indent);
            lines->addLayout(line);
        }
        if (field.style == Style::Template) {  // the title of the group names it; it takes the whole width and the room left
            line->addWidget(editor->widget(), 1);
            lines->setStretchFactor(line, 1);
            line = nullptr;
            continue;
        }
        const bool isRound = field.style == Style::Radio || field.style == Style::RadioDown;
        const bool hasLabel = *field.label && (field.kind != Kind::Yes || isRound) && field.kind != Kind::Font;
        QLabel *label = hasLabel ? editor->makeLabel() : nullptr;
        if (field.style == Style::Picture && label) {  // its name above the box
            auto *column = new QVBoxLayout;
            chrono::setScaledSpacing(column, LineSpacing);
            column->addWidget(label);
            column->addWidget(editor->widget());
            line->addLayout(column);
            continue;
        }
        QList<QWidget *> words;
        if (field.style == Style::RadioDown && label && !target) {
            auto *answers = new AnswersOfLabel(label, editor->widget());
            placed.push_back({answers, line});
            words += answers;
        } else {
            if (label)
                words += label;
            words += editor->widget();
        }
        if (*field.after)
            words += editor->makeAfter();
        for (QWidget *word : words) {
            if (target)  // behind its answer, before the stretch that ends such a line
                target->insertWidget(target->itemAt(target->count() - 1)->spacerItem() ? target->count() - 1 : target->count(), word);
            else
                line->addWidget(word, 0, field.style == Style::RadioDown ? Qt::AlignTop : Qt::Alignment());
        }
    }
    if (line)
        line->addStretch();
    if (placed.empty())
        return;
    whenScaled(this, [this, placed] { placeAnswers(this, placed); });
    // After every word on the page has changed
    showTranslated(this, [this, placed] {
        QMetaObject::invokeMethod(this, [this, placed] { placeAnswers(this, placed); }, Qt::QueuedConnection);
    });
}

void FieldPage::showValues()
{
    for (const auto &[key, editor] : m_editors)
        editor->show(m_access.current(editor->field().key));
    showWhatApplies();
}

void FieldPage::showWhatApplies()
{
    for (const OnlyWhen &each : FieldsOfAnswers) {
        const auto found = m_editors.find(QString::fromLatin1(each.field));
        if (found == m_editors.end())
            continue;
        const bool isChosen = std::get<QString>(m_access.current(each.choice)) == QLatin1StringView(each.answer);
        for (QWidget *widget : std::initializer_list<QWidget *>{found->second->widget(), found->second->label(), found->second->after()}) {
            if (widget)
                widget->setVisible(isChosen);
        }
    }
    for (const auto &[key, editor] : m_editors) {
        editor->setIdle(idleReason(key, m_access.current).value_or(nullptr));
        for (const auto &[answer, button] : editor->options()) {
            const std::optional<const char *> reason = idleOptionReason(key, answer, m_access.current);
            button->setEnabled(!reason);
            button->setToolTip(reason ? translated(*reason) : QString());
        }
    }
    for (const auto &[answer, group] : m_types)
        group->setVisible(std::get<QString>(m_access.current("grid_mode")) == answer);
}

}  // namespace thumbnails
