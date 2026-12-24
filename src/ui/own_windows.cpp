// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/own_windows.h"

#include "chrono/dialog/c_dialog_box.h"
#include "chrono/dialog/c_dialog_window.h"
#include "chrono/dialog/c_save_file_dialog.h"
#include "chrono/dialog/c_window_blocker.h"
#include "chrono/look/window_place.h"
#include "core/paths.h"
#include "core/texts.h"

#include <QAbstractFileIconProvider>
#include <QApplication>
#include <QCheckBox>
#include <QColorDialog>
#include <QComboBox>
#include <QFileDialog>
#include <QFileInfo>
#include <QGridLayout>
#include <QLabel>
#include <QLineEdit>
#include <QPlainTextEdit>
#include <QStyle>
#include <QVBoxLayout>

// --- Version ------------------------------------------------------------
// own_windows.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

QSettings *placesIn = nullptr;

// Folders, files and drives in the program's own icons, never the system's (D-036)
class OwnFileIcons : public QAbstractFileIconProvider {
public:
    QIcon icon(IconType type) const override
    {
        switch (type) {
        case Computer:
            return iconOf(QStyle::SP_ComputerIcon);
        case Desktop:
            return iconOf(QStyle::SP_DesktopIcon);
        case Trashcan:
            return iconOf(QStyle::SP_TrashIcon);
        case Network:
            return iconOf(QStyle::SP_DriveNetIcon);
        case Drive:
            return iconOf(QStyle::SP_DriveHDIcon);
        case Folder:
            return iconOf(QStyle::SP_DirIcon);
        case File:
            break;
        }
        return iconOf(QStyle::SP_FileIcon);
    }
    QIcon icon(const QFileInfo &file) const override { return icon(file.isRoot() ? Drive : file.isDir() ? Folder : File); }

private:
    static QIcon iconOf(QStyle::StandardPixmap which) { return QApplication::style()->standardIcon(which); }
};

// The window a dialog hangs from, never a widget in it: a colour button has a style sheet that would reach the dialog (D-017)
QWidget *windowOf(QWidget *parent)
{
    return parent ? parent->window() : nullptr;
}

// Before the window shows: the icons, the narrow list of kinds and the place it was left at
void prepare(QFileDialog &dialog, const FileQuestion &question)
{
    constexpr int KindCharacters = 20;  // the room the list of kinds asks for; opened, it shows them all
    static OwnFileIcons icons;
    dialog.setOption(QFileDialog::DontUseNativeDialog);
    dialog.setOption(QFileDialog::HideNameFilterDetails);
    dialog.setIconProvider(&icons);
    if (auto *kinds = dialog.findChild<QComboBox *>(u"fileTypeCombo"_s)) {
        kinds->setSizeAdjustPolicy(QComboBox::AdjustToMinimumContentsLengthWithIcon);
        kinds->setMinimumContentsLength(KindCharacters);
    }
    if (!question.filters.isEmpty())
        dialog.setNameFilter(question.filters);
    if (placesIn)
        new chrono::WindowPlace(&dialog, *placesIn, question.place);
}

QStringList chosenIn(QFileDialog &dialog)
{
    return CWindowBlocker::ask(&dialog) == QDialog::Accepted ? dialog.selectedFiles() : QStringList();
}

QStringList askToOpen(QWidget *parent, const FileQuestion &question, QFileDialog::FileMode mode)
{
    QFileDialog dialog(windowOf(parent), question.title, question.start);
    prepare(dialog, question);
    dialog.setFileMode(mode);
    return chosenIn(dialog);
}

// A window with one field, that the main window waits for
bool askField(QWidget *parent, const QString &title, const QString &text, QWidget *field, QSize size)
{
    CDialogWindow window(windowOf(parent));
    window.setWindowTitle(title);
    window.setBlocking(true);
    auto *label = new QLabel(text);
    label->setWordWrap(true);
    auto *rows = new QVBoxLayout;
    rows->addWidget(label);
    rows->addWidget(field);
    window.setContents(rows, {CDialog::Ok, CDialog::Cancel});
    window.setFirstSize(size);
    field->setFocus();
    const bool accepted = window.exec() == QDialog::Accepted;
    field->setParent(nullptr);  // it is read after the window went
    return accepted;
}

}  // namespace

void keepPlacesIn(QSettings *windows)
{
    placesIn = windows;
}

QString askOpenFile(QWidget *parent, const FileQuestion &question)
{
    return askToOpen(parent, question, QFileDialog::ExistingFile).value(0);
}

QStringList askOpenFiles(QWidget *parent, const FileQuestion &question)
{
    return askToOpen(parent, question, QFileDialog::ExistingFiles);
}

QString askSaveFile(QWidget *parent, const FileQuestion &question, const QString &suffix)
{
    CSaveFileDialog dialog(windowOf(parent), question.title);
    prepare(dialog, question);
    const QFileInfo start(question.start);
    if (start.isAbsolute())
        dialog.setDirectory(start.path());
    dialog.setDefaultSuffix(suffix);
    dialog.selectFile(start.fileName());
    return chosenIn(dialog).value(0);
}

QString askFolder(QWidget *parent, const FileQuestion &question, bool &subfolders)
{
    QFileDialog dialog(windowOf(parent), question.title, question.start);
    prepare(dialog, question);
    dialog.setFileMode(QFileDialog::Directory);
    dialog.setOption(QFileDialog::ShowDirsOnly);
    auto *box = new QCheckBox(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Include subfolders")));
    box->setChecked(subfolders);
    box->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Also the videos in the folders inside the folder you pick")));
    auto *grid = qobject_cast<QGridLayout *>(dialog.layout());  // the window Qt draws is a grid
    Q_ASSERT(grid);
    grid->addWidget(box, grid->rowCount(), 0, 1, grid->columnCount());
    const QString folder = chosenIn(dialog).value(0);
    if (!folder.isEmpty())
        subfolders = box->isChecked();
    return folder;
}

std::optional<QColor> askColour(QWidget *parent, const QColor &colour)
{
    QColorDialog dialog(colour, windowOf(parent));
    dialog.setWindowTitle(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Colour")));
    dialog.setOption(QColorDialog::DontUseNativeDialog);
    if (CWindowBlocker::ask(&dialog) != QDialog::Accepted)
        return {};
    return dialog.currentColor();
}

std::optional<QString> askText(QWidget *parent, const QString &title, const QString &label, const QString &start)
{
    QLineEdit field(start);
    field.selectAll();
    if (!askField(parent, title, label, &field, QSize(420, 0)))
        return {};
    return field.text();
}

std::optional<QString> askLines(QWidget *parent, const QString &title, const QString &label)
{
    QPlainTextEdit field;
    field.setTabChangesFocus(true);
    if (!askField(parent, title, label, &field, QSize(640, 320)))
        return {};
    return field.toPlainText();
}

void tell(QWidget *parent, const QString &title, const QString &text)
{
    CDialogBox::ask(title, text, CDialogBox::Type::Information, {CDialogBox::Ok}, windowOf(parent));
}

bool askYesNo(QWidget *parent, const QString &title, const QString &text)
{
    return CDialogBox::ask(title, text, CDialogBox::Type::Confirmation, {CDialogBox::Yes, CDialogBox::No}, windowOf(parent)) == CDialogBox::Yes;
}

}  // namespace thumbnails
