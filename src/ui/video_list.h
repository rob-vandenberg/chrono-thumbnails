// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "core/web_address.h"

#include <QHash>
#include <QTreeWidget>

#include <optional>
#include <vector>

// --- Version ------------------------------------------------------------
// video_list.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

// The videos of the main window, a row each: the mark of its run, its length, its name, its size or how far it is, and a cross
// that takes it out
class VideoList : public QTreeWidget {
    Q_OBJECT

public:
    // Where a video stands in the run. What the cells show follows it, and nothing is read back from them (D-034)
    enum class State { Idle, Ready, Done, Failed, Cancelled };
    enum class SortBy { Name, Date };
    struct Sort {
        SortBy by;
        bool isUpwards;
        bool operator==(const Sort &) const = default;
    };
    static constexpr const char *DoneMark = "\u2714";

    explicit VideoList(const QList<int> &keptWidths, QWidget *parent = nullptr);

    std::vector<Video> videos() const;
    bool isEmpty() const { return topLevelItemCount() == 0; }
    bool hasSelection() const { return !selectedItems().isEmpty(); }
    bool hasCompleted() const;
    // A row for every video that has none yet; gives those
    std::vector<Video> add(const std::vector<Video> &videos);
    void removeSelected();
    void removeCompleted();
    void removeAll();
    void moveSelected(int step);
    void moveSelectedToEnd(bool upwards);

    const std::optional<Sort> &sort() const { return m_sort; }
    // Without a sort the videos stand in the order they were added in
    void setSort(const std::optional<Sort> &sort);

    // In seconds; nothing for a video that cannot be read, with the reason
    void showLength(const QString &video, std::optional<double> seconds, const QString &reason);
    void showFileSize(const QString &video, qint64 bytes);
    // The rows cannot be chosen or changed while a run goes
    void setLocked(bool locked);
    void showReady();
    void showBusy(const QString &video);
    void showProgress(const QString &video, int done, int total);
    void showDone(const QString &video, bool isSkipped, const QStringList &sheets, const QStringList &notes);
    void showFailed(const QString &video, const QString &reason);
    void showCancelled(const QString &video);
    // The rows whose video never started are as before the run
    void showUnstartedAgain();

    void showDropMark(bool shown);
    // The widths of the columns at 100 %
    QList<int> widths() const;

signals:
    // Rows came, went or changed their state or place
    void changed();

protected:
    void resizeEvent(QResizeEvent *event) override;

private:
    enum Column { Mark, Length, File, Size, Remove, Columns };

    QTreeWidgetItem *rowOf(const QString &video) const { return m_rows.value(video); }
    std::vector<QTreeWidgetItem *> rows() const;
    void setState(QTreeWidgetItem *row, State state);
    static State stateOf(const QTreeWidgetItem *row);
    void showInSizeCell(QTreeWidgetItem *row, const QString &text, const QString &hover = {});
    void showOwnSize(QTreeWidgetItem *row);
    template <typename Test>
    void removeWhere(Test test);
    void place(const std::vector<QTreeWidgetItem *> &order);
    void move(const std::vector<QTreeWidgetItem *> &order);
    void sortRows();
    void showHeader();
    // The words of a row that come from the program, in the language in use
    void showWords(QTreeWidgetItem *row);
    QList<int> ownWidths() const;
    // File takes the width that is left, so the columns fill the list exactly
    void fitColumns(int changed = -1, int before = 0, int now = 0);
    void rescale();

    QHash<QString, QTreeWidgetItem *> m_rows;
    int m_added = 0;
    std::optional<Sort> m_sort;
    Qt::FocusPolicy m_focus;
    int m_rowHeight = 0;
    int m_scale;
    bool m_isFitting = false;
};

}  // namespace thumbnails
