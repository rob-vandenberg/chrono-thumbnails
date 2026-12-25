// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/video_list.h"

#include "chrono/look/program_scale.h"
#include "core/header_text.h"
#include "core/disk_files.h"
#include "core/texts.h"
#include "ui/language_switch.h"
#include "ui/list_icons.h"

#include <QDateTime>
#include <QFileInfo>
#include <QHeaderView>

#include <algorithm>
#include <limits>

// --- Version ------------------------------------------------------------
// video_list.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using chrono::scaledSize;

namespace thumbnails {

namespace {

enum Role { VideoRole = Qt::UserRole, SizeRole, StateRole, AddedRole, LengthKnownRole, UnreadableRole, SkippedRole, SheetsRole, ReasonRole };

constexpr int DropMark = 2;
const char *const FailedMark = "\u2718";
const char *const RemoveMark = "\u2715";
const char *const ReadyText = QT_TRANSLATE_NOOP("ChronoThumbnails", "Ready for processing");
const char *const SkippedText = QT_TRANSLATE_NOOP("ChronoThumbnails", "Skipped: sheet exists");
const char *const CancelledText = QT_TRANSLATE_NOOP("ChronoThumbnails", "Cancelled");
const char *const FramesText = QT_TRANSLATE_NOOP("ChronoThumbnails", "%v of %m frames, %p%");

// Of a web address until the server tells it (D-027)
const QString UnknownSize = u"?"_s;

QString sizeText(qint64 bytes)
{
    constexpr double Kilobyte = 1024;
    constexpr double Megabyte = 1024 * 1024;
    const double size = double(bytes);
    return size >= Megabyte ? fixedText(size / Megabyte, 1) + u" MB"_s : fixedText(size / Kilobyte, 0) + u" KB"_s;
}

QString videoOf(const QTreeWidgetItem *row)
{
    return row->data(0, VideoRole).toString();
}

}  // namespace

VideoList::VideoList(const QList<int> &keptWidths, QWidget *parent)
    : QTreeWidget(parent), m_focus(focusPolicy()), m_rowHeight(QProgressBar().sizeHint().height()), m_scale(chrono::programScale())
{
    setColumnCount(Columns);
    setRootIsDecorated(false);
    setAlternatingRowColors(true);
    setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    setSelectionMode(ExtendedSelection);
    setTextElideMode(Qt::ElideMiddle);  // a long path keeps the name of the file in view
    for (const int column : {Length, Size})
        headerItem()->setTextAlignment(column, Qt::AlignCenter);
    header()->setStretchLastSection(false);
    header()->setSectionResizeMode(QHeaderView::Interactive);
    showTranslated(this, [this] {
        showHeader();
        for (QTreeWidgetItem *row : rows())
            showWords(row);
    });

    const QList<int> own = ownWidths();
    m_isFitting = true;
    for (int column = 0; column < Columns; ++column)
        setColumnWidth(column, keptWidths.size() == Columns ? scaledSize(keptWidths[column]) : own[column]);
    m_isFitting = false;
    connect(header(), &QHeaderView::sectionResized, this, &VideoList::fitColumns);
    connect(this, &QTreeWidget::itemSelectionChanged, this, &VideoList::changed);
    connect(this, &QTreeWidget::itemClicked, this, [this](const QTreeWidgetItem *row, int column) {
        if (column == Remove && selectionMode() != NoSelection)
            removeWhere([row](const QTreeWidgetItem *each) { return each == row; });
    });
    chrono::whenScaled(this, [this] { rescale(); });
}

void VideoList::showHeader()
{
    setHeaderLabels({QString(), translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Length")), translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "File")),
                     translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Size")), QString()});
}

void VideoList::showWords(QTreeWidgetItem *row)
{
    row->setToolTip(Remove, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Remove this video from the list")));
    if (row->data(0, UnreadableRole).toBool())
        row->setText(Length, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "unreadable")));
    const QStringList sheets = row->data(0, SheetsRole).toStringList();
    const QString reason = row->data(0, ReasonRole).toString();
    switch (stateOf(row)) {
    case State::Idle:
        break;
    case State::Ready:
        if (auto *bar = qobject_cast<QProgressBar *>(itemWidget(row, Size)))  // it is worked on
            bar->setFormat(translated(FramesText));
        else
            showInSizeCell(row, translated(ReadyText));
        break;
    case State::Done:
        if (row->data(0, SkippedRole).toBool())
            showInSizeCell(row, translated(SkippedText), translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{output} already existed"), {{"output", sheets.value(0)}}));
        else
            showInSizeCell(row, row->data(0, SizeRole).toString(), sheets.join(u'\n'));
        break;
    case State::Failed:
        showInSizeCell(row, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Failed: {error}"), {{"error", reason}}), reason);
        break;
    case State::Cancelled:
        showInSizeCell(row, translated(CancelledText));
        break;
    }
}

QList<int> VideoList::ownWidths() const
{
    const QFontMetrics metrics = fontMetrics();
    const auto wide = [&metrics](const QString &text) { return metrics.horizontalAdvance(text); };
    // Every text of its own that the cell can show; the reason of a failure is on hover
    const QString frames = translated(FramesText).replace("%v"_L1, "9999"_L1).replace("%m"_L1, "9999"_L1).replace("%p"_L1, "100"_L1);
    const int size = std::max({wide(translated(ReadyText)), wide(translated(SkippedText)), wide(translated(CancelledText)), wide(frames)});
    return {wide(QString::fromUtf8(DoneMark) + QString::fromUtf8(FailedMark)) + scaledSize(12), wide(u"00:00:00"_s) + scaledSize(24), 0,
            size + scaledSize(32), wide(QString::fromUtf8(RemoveMark)) + scaledSize(20)};
}

std::vector<QTreeWidgetItem *> VideoList::rows() const
{
    std::vector<QTreeWidgetItem *> all;
    for (int at = 0; at < topLevelItemCount(); ++at)
        all.push_back(topLevelItem(at));
    return all;
}

std::vector<Video> VideoList::videos() const
{
    std::vector<Video> all;
    for (const QTreeWidgetItem *row : rows())
        all.push_back(Video::fromText(videoOf(row)));
    return all;
}

VideoList::State VideoList::stateOf(const QTreeWidgetItem *row)
{
    return State(row->data(0, StateRole).toInt());
}

void VideoList::setState(QTreeWidgetItem *row, State state)
{
    row->setData(0, StateRole, int(state));
}

bool VideoList::hasCompleted() const
{
    const std::vector<QTreeWidgetItem *> all = rows();
    return std::any_of(all.begin(), all.end(), [](const QTreeWidgetItem *row) { return stateOf(row) == State::Done; });
}

std::vector<Video> VideoList::add(const std::vector<Video> &videos)
{
    std::vector<Video> added;
    for (const Video &video : videos) {
        if (m_rows.contains(video.text()))
            continue;
        QString size = UnknownSize;
        if (!video.isWeb() && disk::exists(video.text()))
            size = sizeText(disk::sizeOf(video.text()));
        auto *row = new QTreeWidgetItem({QString(), QString(), video.shown(), size, QString::fromUtf8(RemoveMark)});
        row->setData(0, VideoRole, video.text());
        row->setData(0, SizeRole, size);
        row->setData(0, AddedRole, ++m_added);
        setState(row, State::Idle);
        row->setSizeHint(Size, QSize(0, m_rowHeight));
        for (const int column : {Mark, Length, Size, Remove})
            row->setTextAlignment(column, Qt::AlignCenter);
        showWords(row);
        addTopLevelItem(row);
        m_rows.insert(video.text(), row);
        added.push_back(video);
    }
    if (!added.empty() && m_sort)
        sortRows();
    emit changed();
    return added;
}

template <typename Test>
void VideoList::removeWhere(Test test)
{
    for (QTreeWidgetItem *row : rows()) {
        if (test(row)) {
            m_rows.remove(videoOf(row));
            delete row;
        }
    }
    emit changed();
}

void VideoList::removeSelected()
{
    removeWhere([](const QTreeWidgetItem *row) { return row->isSelected(); });
}

void VideoList::removeCompleted()
{
    removeWhere([](const QTreeWidgetItem *row) { return stateOf(row) == State::Done; });
}

void VideoList::removeAll()
{
    removeWhere([](const QTreeWidgetItem *) { return true; });
}

void VideoList::place(const std::vector<QTreeWidgetItem *> &order)
{
    // Every row out and back: the choice goes with it, and is told once
    const QSignalBlocker quiet(this);
    std::vector<bool> chosen;
    for (const QTreeWidgetItem *row : order)
        chosen.push_back(row->isSelected());
    while (topLevelItemCount() > 0)
        takeTopLevelItem(0);
    for (QTreeWidgetItem *row : order)
        addTopLevelItem(row);
    for (size_t at = 0; at < order.size(); ++at)
        order[at]->setSelected(chosen[at]);
}

void VideoList::move(const std::vector<QTreeWidgetItem *> &order)
{
    if (order == rows())
        return;
    place(order);
    // The moved rows stay in view, so a move in a long list never throws the person back to the top
    const auto first = std::find_if(order.begin(), order.end(), [](const QTreeWidgetItem *row) { return row->isSelected(); });
    if (first != order.end()) {
        setCurrentItem(*first, File, QItemSelectionModel::NoUpdate);
        scrollToItem(*first);
    }
    emit changed();
}

void VideoList::moveSelected(int step)
{
    std::vector<QTreeWidgetItem *> order = rows();
    const int count = int(order.size());
    // From the side the rows go to; a chosen row against another chosen one that cannot move stays
    for (int at = step < 0 ? 1 : count - 2; at >= 0 && at < count; at -= step) {
        if (order[size_t(at)]->isSelected() && !order[size_t(at + step)]->isSelected())
            std::swap(order[size_t(at)], order[size_t(at + step)]);
    }
    move(order);
}

void VideoList::moveSelectedToEnd(bool upwards)
{
    std::vector<QTreeWidgetItem *> order = rows();
    std::stable_partition(order.begin(), order.end(), [upwards](const QTreeWidgetItem *row) { return row->isSelected() == upwards; });
    move(order);
}

void VideoList::setSort(const std::optional<Sort> &sort)
{
    m_sort = sort;
    sortRows();
    emit changed();
}

void VideoList::sortRows()
{
    std::vector<QTreeWidgetItem *> order = rows();
    if (!m_sort) {
        std::stable_sort(order.begin(), order.end(), [](const QTreeWidgetItem *first, const QTreeWidgetItem *second) {
            return first->data(0, AddedRole).toInt() < second->data(0, AddedRole).toInt();
        });
    } else {
        using Key = std::pair<qint64, QString>;
        std::vector<std::pair<Key, QTreeWidgetItem *>> keyed;
        for (QTreeWidgetItem *row : order) {
            const QString video = videoOf(row);
            // A file that cannot be read, or a web address, counts as the newest
            const qint64 date = m_sort->by == SortBy::Name ? 0 : disk::exists(video) ? disk::changedAt(video).toMSecsSinceEpoch() : std::numeric_limits<qint64>::max();
            keyed.push_back({{date, video.toLower()}, row});
        }
        const bool isUpwards = m_sort->isUpwards;
        std::stable_sort(keyed.begin(), keyed.end(), [isUpwards](const auto &first, const auto &second) {
            return isUpwards ? first.first < second.first : second.first < first.first;
        });
        std::transform(keyed.begin(), keyed.end(), order.begin(), [](const auto &each) { return each.second; });
    }
    place(order);
}

void VideoList::showLength(const QString &video, std::optional<double> seconds, const QString &reason)
{
    QTreeWidgetItem *row = rowOf(video);
    if (!row || row->data(0, LengthKnownRole).toBool())
        return;
    row->setData(0, LengthKnownRole, true);
    row->setData(0, UnreadableRole, !seconds);
    if (seconds)
        row->setText(Length, clockText(*seconds));
    showWords(row);
    row->setToolTip(Length, reason);
}

void VideoList::showFileSize(const QString &video, qint64 bytes)
{
    QTreeWidgetItem *row = rowOf(video);
    if (!row)
        return;
    const bool wasUnknown = row->data(0, SizeRole).toString() == UnknownSize;
    row->setData(0, SizeRole, sizeText(bytes));
    if (wasUnknown && stateOf(row) == State::Idle)  // else the cell shows a word of the run
        showOwnSize(row);
}

void VideoList::setLocked(bool locked)
{
    if (locked) {
        clearSelection();
        setSelectionMode(NoSelection);
        selectionModel()->clearCurrentIndex();  // its frame looks like a choice
        setFocusPolicy(Qt::NoFocus);
        clearFocus();
    } else {
        setSelectionMode(ExtendedSelection);
        setFocusPolicy(m_focus);
    }
}

void VideoList::showInSizeCell(QTreeWidgetItem *row, const QString &text, const QString &hover)
{
    removeItemWidget(row, Size);
    row->setText(Size, text);
    row->setToolTip(Size, hover);
}

void VideoList::showOwnSize(QTreeWidgetItem *row)
{
    showInSizeCell(row, row->data(0, SizeRole).toString());
}

void VideoList::showReady()
{
    for (QTreeWidgetItem *row : rows()) {
        setState(row, State::Ready);
        row->setText(Mark, {});
        row->setToolTip(Mark, {});
        removeItemWidget(row, Size);
        showWords(row);
    }
}

void VideoList::showBusy(const QString &video)
{
    QTreeWidgetItem *row = rowOf(video);
    if (!row)
        return;
    auto *bar = new PlainProgressBar;
    bar->setRange(0, 0);  // busy until the number of frames is known
    bar->setFormat(translated(FramesText));
    row->setText(Size, {});
    setItemWidget(row, Size, bar);
    scrollToItem(row, EnsureVisible);
}

void VideoList::showProgress(const QString &video, int done, int total)
{
    QTreeWidgetItem *row = rowOf(video);
    if (auto *bar = row ? qobject_cast<QProgressBar *>(itemWidget(row, Size)) : nullptr) {
        bar->setRange(0, total);
        bar->setValue(done);
    }
}

void VideoList::showDone(const QString &video, bool isSkipped, const QStringList &sheets, const QStringList &notes)
{
    QTreeWidgetItem *row = rowOf(video);
    if (!row)
        return;
    setState(row, State::Done);
    row->setText(Mark, QString::fromUtf8(DoneMark));
    row->setToolTip(Mark, notes.join(u'\n'));
    row->setData(0, SkippedRole, isSkipped);
    row->setData(0, SheetsRole, sheets);
    showWords(row);
    emit changed();
}

void VideoList::showFailed(const QString &video, const QString &reason)
{
    QTreeWidgetItem *row = rowOf(video);
    if (!row)
        return;
    setState(row, State::Failed);
    row->setText(Mark, QString::fromUtf8(FailedMark));
    row->setToolTip(Mark, reason);
    row->setData(0, ReasonRole, reason);
    showWords(row);
    emit changed();
}

void VideoList::showCancelled(const QString &video)
{
    QTreeWidgetItem *row = rowOf(video);
    if (!row)
        return;
    setState(row, State::Cancelled);
    showWords(row);
    emit changed();
}

void VideoList::showUnstartedAgain()
{
    for (QTreeWidgetItem *row : rows()) {
        if (stateOf(row) == State::Ready) {
            setState(row, State::Idle);
            showOwnSize(row);
        }
    }
}

void VideoList::showDropMark(bool shown)
{
    setStyleSheet(shown ? u"QTreeWidget { border: %1px solid palette(highlight); }"_s.arg(scaledSize(DropMark)) : QString());
}

QList<int> VideoList::widths() const
{
    QList<int> widths;
    for (int column = 0; column < Columns; ++column)
        widths += qRound(columnWidth(column) * 100.0 / chrono::programScale());
    return widths;
}

void VideoList::fitColumns(int changed, int before, int now)
{
    if (m_isFitting)
        return;
    m_isFitting = true;  // a new width calls this again at once
    const int smallest = header()->minimumSectionSize();
    const auto others = [this] { return columnWidth(Mark) + columnWidth(Length) + columnWidth(Size) + columnWidth(Remove); };
    if (changed == File)  // the edge between File and Size moves: Size takes the difference
        setColumnWidth(Size, std::max(smallest, columnWidth(Size) - (now - before)));
    const int room = viewport()->width();
    const int tooWide = others() + smallest - room;
    if (tooWide > 0 && changed != -1 && changed != File)
        setColumnWidth(changed, std::max(smallest, columnWidth(changed) - tooWide));
    setColumnWidth(File, std::max(smallest, room - others()));
    m_isFitting = false;
}

void VideoList::rescale()
{
    const double ratio = double(chrono::programScale()) / m_scale;
    m_scale = chrono::programScale();
    m_rowHeight = QProgressBar().sizeHint().height();
    if (ratio == 1)
        return;
    m_isFitting = true;
    for (const int column : {Mark, Length, Size, Remove})
        setColumnWidth(column, qRound(columnWidth(column) * ratio));
    m_isFitting = false;
    fitColumns();
    for (QTreeWidgetItem *row : rows())
        row->setSizeHint(Size, QSize(0, m_rowHeight));
    doItemsLayout();
}

void VideoList::resizeEvent(QResizeEvent *event)
{
    QTreeWidget::resizeEvent(event);
    fitColumns();
}

}  // namespace thumbnails
