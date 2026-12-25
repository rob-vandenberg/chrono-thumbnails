// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/main_window.h"

#include "chrono/about_box/c_about_box.h"
#include "chrono/dialog/c_dialog_box.h"
#include "chrono/dialog/c_window_blocker.h"
#include "chrono/look/program_scale.h"
#include "chrono/look/scaled_sizes.h"
#include "chrono/look/window_place.h"
#include "chrono/program_restart/c_program_restart.h"
#include "chrono/updates/c_update_steps.h"
#include "chrono/updates/c_updater.h"
#include "config/profile.h"
#include "config/settings_folder.h"
#include "core/disk_files.h"
#include "core/paths.h"
#include "core/texts.h"
#include "core/video_names.h"
#include "engine/file_list.h"
#include "engine/grab.h"
#include "ui/application_setup.h"
#include "ui/background_run.h"
#include "ui/language_switch.h"
#include "ui/list_icons.h"
#include "ui/own_windows.h"
#include "ui/preferences_window.h"
#include "ui/program_settings.h"
#include "ui/sheet_run.h"
#include "ui/small_widgets.h"
#include "ui/window_settings.h"

#include <QApplication>
#include <QCloseEvent>
#include <QComboBox>
#include <QDir>
#include <QFileInfo>
#include <QGridLayout>
#include <QGroupBox>
#include <QLabel>
#include <QMimeData>
#include <QPushButton>
#include <QShortcut>
#include <QStyle>

// --- Version ------------------------------------------------------------
// main_window.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using chrono::scaledSize;
using chrono::whenScaled;

namespace thumbnails {

namespace {

// The file a dropped address stands for, by its exact name
QString droppedFile(const QUrl &url)
{
    const QString path = url.toLocalFile();
#ifdef Q_OS_UNIX
    if (!path.isEmpty() && url.host().isEmpty())
        return disk::textOf(QByteArray::fromPercentEncoding(url.path(QUrl::FullyEncoded).toLatin1()));
#endif
    return path;
}

const QString PlaceKey = u"main-window"_s;
const char *const ListFiles = QT_TRANSLATE_NOOP("ChronoThumbnails", "Lists of videos (*.txt *.lst);;All files (*)");

// Air between two sets of buttons, in halves of the height of a button
void addButtonAir(QBoxLayout *layout, int halves)
{
    auto *air = new QSpacerItem(0, 0);
    layout->addSpacerItem(air);
    const bool isAcross = layout->direction() == QBoxLayout::LeftToRight;
    whenScaled(layout, [layout, air, halves, isAcross] {
        const int room = QPushButton().sizeHint().height() * halves / 2;
        air->changeSize(isAcross ? room : 0, isAcross ? 0 : room, isAcross ? QSizePolicy::Fixed : QSizePolicy::Minimum,
                        isAcross ? QSizePolicy::Minimum : QSizePolicy::Fixed);
        layout->invalidate();
    });
}

QBoxLayout *without(QBoxLayout *layout)
{
    layout->setContentsMargins(0, 0, 0, 0);
    return layout;
}

QLabel *label(const char *text)
{
    auto *made = new QLabel;
    showTranslated(made, [made, text] { made->setText(translated(text)); });
    return made;
}

// A long address cannot wrap and would widen the window: its middle becomes "…"
QString shortened(const QString &address)
{
    constexpr qsizetype Longest = 100;
    if (address.size() <= Longest)
        return address;
    const qsizetype kept = Longest - 1;
    return address.first(kept - kept / 3) + u'…' + address.last(kept / 3);
}

}  // namespace

MainWindow::MainWindow(ProgramSettings &settings)
    : m_settings(settings)
    , m_list(new VideoList(settings.values().itemColumns))
    , m_updater(new CUpdater({u"Chrono Thumbnails"_s, u"rob-vandenberg/chrono-thumbnails"_s, QStringLiteral(THUMBNAILS_VERSION)}, settings.windows(), this))
    , m_updateSteps(new CUpdateSteps(*m_updater, this))
{
    constexpr int Edge = 12;
    setWindowTitle(u"Chrono Thumbnails "_s + QStringLiteral(THUMBNAILS_VERSION));
    auto *box = new QGroupBox;
    auto *grid = new QGridLayout(box);  // the bar and the row under it share the column of the list, so they are as wide
    whenScaled(grid, [box, grid] {
        const auto margin = [box](QStyle::PixelMetric which) { return box->style()->pixelMetric(which, nullptr, box); };
        grid->setContentsMargins(margin(QStyle::PM_LayoutLeftMargin), 0, margin(QStyle::PM_LayoutRightMargin), margin(QStyle::PM_LayoutBottomMargin));
    });
    grid->addLayout(lineAboveList(), 0, 0);
    grid->addWidget(m_list, 1, 0);
    grid->addLayout(columnRightOfList(), 1, 1);
    grid->addLayout(linesUnderList(), 2, 0);
    grid->addLayout(bottomLine(), 3, 0);
    auto *middle = new QWidget;
    auto *whole = new QVBoxLayout(middle);
    chrono::setScaledMargins(whole, QMargins(Edge, Edge, Edge, Edge));
    whole->addWidget(box);
    setCentralWidget(middle);
    setAcceptDrops(true);

    connect(m_list, &VideoList::changed, this, &MainWindow::showButtons);
    connect(&m_settings, &ProgramSettings::shortcutsKept, this, &MainWindow::takeKeys);
    connectUpdates();
    takeKeys();
    whenScaled(this, [this] {
        showIcons();
        showSortButtons();
    });
    showTranslated(this, [this] {
        showSortButtons();
        showButtons();
    });
    showMessage({});
    fillProfiles(m_settings.values().lastProfile);  // it may have something to tell
    takeOverOldPlace(this, m_settings.windows(), u"old/main_window"_s, PlaceKey);
    new chrono::WindowPlace(this, m_settings.windows(), PlaceKey, QSize(1200, 700));
}

QPushButton *MainWindow::button(const char *text, const char *hover, std::function<void()> action)
{
    auto *made = new QPushButton;
    showTranslated(made, [made, text, hover] {
        made->setText(translated(text));
        if (hover)
            made->setToolTip(translated(hover));
    });
    connect(made, &QPushButton::clicked, this, std::move(action));
    return made;
}

QPushButton *MainWindow::signButton(const char *hover, std::function<void()> action)
{
    auto *made = new QPushButton;
    made->setFocusPolicy(Qt::NoFocus);  // Tab stays in the list and its buttons
    if (hover)
        showTranslated(made, [made, hover] { made->setToolTip(translated(hover)); });
    connect(made, &QPushButton::clicked, this, std::move(action));
    return made;
}

QLayout *MainWindow::lineAboveList()
{
    constexpr int BetweenSets = 16;
    m_profiles = new QComboBox;
    showTranslated(m_profiles, [this] { m_profiles->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profile used for every video in the run"))); });
    m_cogwheel = signButton(QT_TRANSLATE_NOOP("ChronoThumbnails", "The profiles, where the sheets go, and the program's own settings"), [this] { showPreferences(true); });
    m_cogwheel->setFlat(true);
    whenScaled(m_cogwheel, [this] {
        const int height = m_profiles->sizeHint().height();
        m_cogwheel->setFixedSize(height, height);
        m_cogwheel->setIconSize(QSize(height * 2 / 3, height * 2 / 3));
    });
    m_moves = {
        {int(Move::ToTop), signButton(QT_TRANSLATE_NOOP("ChronoThumbnails", "Move the chosen videos to the top of the list"), [this] { m_list->moveSelectedToEnd(true); })},
        {int(Move::Up), signButton(QT_TRANSLATE_NOOP("ChronoThumbnails", "Move the chosen videos one place up"), [this] { m_list->moveSelected(-1); })},
        {int(Move::Down), signButton(QT_TRANSLATE_NOOP("ChronoThumbnails", "Move the chosen videos one place down"), [this] { m_list->moveSelected(1); })},
        {int(Move::ToBottom), signButton(QT_TRANSLATE_NOOP("ChronoThumbnails", "Move the chosen videos to the bottom of the list"), [this] { m_list->moveSelectedToEnd(false); })},
    };
    m_sortLabel = label(QT_TRANSLATE_NOOP("ChronoThumbnails", "Sort:"));
    m_sortName = signButton(QT_TRANSLATE_NOOP("ChronoThumbnails", "Sort the list of files by name; press again to turn it around, and once more to use the order you added them in"),
                            [this] { pressSort(VideoList::SortBy::Name); });
    m_sortDate = signButton(QT_TRANSLATE_NOOP("ChronoThumbnails", "Sort the list of files by the file's date and time; press again to turn it around, and once more to use the order you added them in"),
                            [this] { pressSort(VideoList::SortBy::Date); });

    auto *line = without(new QHBoxLayout);
    line->addWidget(label(QT_TRANSLATE_NOOP("ChronoThumbnails", "Profile:")));
    line->addWidget(m_profiles);
    line->addWidget(m_cogwheel);
    line->addStretch();
    for (const auto &[move, made] : m_moves)
        line->addWidget(made);
    chrono::addScaledSpacing(line, BetweenSets);
    line->addWidget(m_sortLabel);
    for (QPushButton *sort : {m_sortName, m_sortDate}) {
        sort->setCheckable(true);
        line->addWidget(sort);
    }
    return line;
}

QLayout *MainWindow::columnRightOfList()
{
    m_start = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Start"), nullptr, [this] { start(); });
    m_stop = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Stop"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Stop making sheets; the work waits while you are asked"), [this] { stop(); });
    m_remove = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Remove"), nullptr, [this] { m_list->removeSelected(); });
    m_clearCompleted = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Clear Completed"), nullptr, [this] { m_list->removeCompleted(); });
    showTranslated(m_clearCompleted, [this] {
        m_clearCompleted->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Remove the videos marked {mark}"), {{"mark", QString::fromUtf8(VideoList::DoneMark)}}));
    });
    m_clear = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Clear All"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Remove every video from the list"), [this] { m_list->removeAll(); });
    m_preferences = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Preferences"), QT_TRANSLATE_NOOP("ChronoThumbnails", "The profiles, where the sheets go, and the program's own settings"),
                           [this] { showPreferences(false); });
    auto *column = new QVBoxLayout;
    column->addWidget(m_start);
    column->addWidget(m_stop);
    addButtonAir(column, 1);
    column->addWidget(m_remove);
    column->addWidget(m_clearCompleted);
    column->addWidget(m_clear);
    addButtonAir(column, 3);
    column->addWidget(m_preferences);
    column->addStretch();
    return column;
}

QLayout *MainWindow::linesUnderList()
{
    m_progressLabel = label(QT_TRANSLATE_NOOP("ChronoThumbnails", "Progress"));
    m_count = new QLabel;
    m_progress = new PlainProgressBar;
    m_message = new QLabel;
    m_message->setWordWrap(true);
    m_message->setTextFormat(Qt::PlainText);
    auto *line = without(new QHBoxLayout);
    line->addWidget(m_progressLabel);
    line->addStretch();
    line->addWidget(m_count);
    auto *column = without(new QVBoxLayout);
    column->addLayout(line);
    column->addWidget(m_progress);
    column->addWidget(m_message);
    return column;
}

QLayout *MainWindow::bottomLine()
{
    m_addFolders = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Add Folders"), nullptr, [this] { askFolder(); });
    m_addFiles = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Add Files"), nullptr, [this] { askFiles(); });
    m_addAddresses = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Add URL"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Add videos by web address (http, https, ftp, …), one per line"),
                            [this] { askAddresses(); });
    m_import = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Import List"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Add the videos of a list file to this list"), [this] { importList(); });
    m_export = button(QT_TRANSLATE_NOOP("ChronoThumbnails", "Export List"), QT_TRANSLATE_NOOP("ChronoThumbnails", "Write this list of videos to a file"), [this] { exportList(); });
    m_parallel = new NarrowSpinBox;
    m_parallel->setRange(1, std::numeric_limits<int>::max());  // no most of the program's own
    m_parallel->setValue(m_settings.values().parallelVideos);
    showTranslated(m_parallel, [this] { m_parallel->setToolTip(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "How many videos are worked on at the same time"))); });
    connect(m_parallel, &QSpinBox::valueChanged, this, [this](int value) { m_settings.values().parallelVideos = value; });

    auto *line = new QHBoxLayout;
    for (QPushButton *add : {m_addFolders, m_addFiles, m_addAddresses})
        line->addWidget(add);
    addButtonAir(line, 2);
    line->addWidget(m_import);
    line->addWidget(m_export);
    line->addStretch();
    line->addWidget(label(QT_TRANSLATE_NOOP("ChronoThumbnails", "Videos at the same time:")));
    line->addWidget(m_parallel);
    return line;
}

void MainWindow::connectUpdates()
{
    const CUpdater::HowOften often = howOftenOf(m_settings.values().program.text("update_check"_L1));
    if (m_updater->howOften() != often)
        m_updater->setHowOften(often);
    m_updateSteps->offerWhenFound();
    connect(m_updater, &CUpdater::restartRequested, this, [this] {
        CProgramRestart::ask({}, m_updater->installedProgramFile());
        leave();
    });
    connect(m_updater, &CUpdater::quitRequested, this, &MainWindow::leave);
}

void MainWindow::startUpdateChecks()
{
    m_updater->startAutomaticChecks();
}

void MainWindow::takeKeys()
{
    // Every key presses its button, so a key can never do what the button cannot do at that moment
    const std::pair<const char *, QPushButton *> buttons[] = {{"add_files", m_addFiles}, {"add_folders", m_addFolders}, {"remove", m_remove},
                                                              {"clear", m_clear}, {"start", m_start}, {"settings", m_preferences}};
    if (m_shortcuts.empty()) {
        for (const auto &[action, pressed] : buttons) {
            auto *shortcut = new QShortcut(this);
            connect(shortcut, &QShortcut::activated, pressed, &QPushButton::click);
            m_shortcuts.emplace(QString::fromLatin1(action), shortcut);
        }
        auto *about = new QShortcut(this);
        connect(about, &QShortcut::activated, this, &MainWindow::showAbout);
        m_shortcuts.emplace(u"about"_s, about);
        auto *stopKey = new QShortcut(QKeySequence(Qt::Key_Escape), this);
        connect(stopKey, &QShortcut::activated, m_stop, &QPushButton::click);
    }
    for (const auto &[action, shortcut] : m_shortcuts)
        shortcut->setKeys(keysOf(m_settings.values().shortcuts, action));
}

void MainWindow::fillProfiles(const QString &chosen)
{
    const QString standard = u"Default"_s;
    QStringList names = listProfiles();
    if (names.isEmpty()) {
        try {
            saveProfile(Profile(standard));
        } catch (const PersonError &error) {
            showMessage({translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The default profile could not be saved ({value})."), {{"value", error.message()}})});
        }
        names = {standard};
    }
    m_profiles->clear();
    m_profiles->addItems(names);
    if (names.contains(chosen))
        m_profiles->setCurrentText(chosen);
    m_profiles->setMinimumWidth(0);
    m_profiles->setMinimumWidth(2 * m_profiles->sizeHint().width());
}

PreferencesWindow *MainWindow::showPreferences(bool atProfile)
{
    if (!m_preferencesWindow) {
        m_preferencesWindow = new PreferencesWindow(m_settings, m_updater, m_profiles->currentText(), [this] {
            emit resetAsked();
            CProgramRestart::ask();
            leave();
        }, this);
        connect(m_preferencesWindow, &PreferencesWindow::closed, this, &MainWindow::fillProfiles);
    }
    m_preferencesWindow->showAt(atProfile ? PreferencesWindow::Page::Layout : PreferencesWindow::Page::General);
    return m_preferencesWindow;
}

void MainWindow::showAbout()
{
    if (!m_about) {
        CAboutBox::setScaling([](int pixels) { return scaledSize(pixels); });
        CAboutBox::Program program;
        program.displayName = u"Chrono Thumbnails"_s;
        program.version = QStringLiteral(THUMBNAILS_VERSION);
        program.firstReleaseYear = 2026;
        program.icon = windowIcon();
        program.licenseFile = QCoreApplication::applicationDirPath() + "/LICENSE"_L1;
        program.repositoryUrl = u"https://github.com/rob-vandenberg/chrono-thumbnails"_s;
        m_about = new CAboutBox(program, this);
        m_about->setAttribute(Qt::WA_DeleteOnClose);
        m_updateSteps->serve(m_about);
        whenScaled(m_about, [about = m_about.data()] { about->rescale(); });
        m_about->keepPlace(m_settings.windows(), u"about_window"_s);
        m_about->show();
    }
    m_about->raise();
    m_about->activateWindow();
}

bool MainWindow::isRunning() const
{
    return m_run;
}

void MainWindow::comeForward()
{
    if (isMinimized())
        showNormal();
    raise();
    activateWindow();
}

QSet<QString> MainWindow::videoExtensions() const
{
    return chosenExtensions(m_settings.values().program.text("video_extensions"_L1));
}

void MainWindow::askFolder()
{
    bool subfolders = m_settings.values().includeSubfolders;
    const QString folder = thumbnails::askFolder(this, {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Add a folder")), m_settings.values().lastFolder, {}, u"add_folder"_s}, subfolders);
    if (folder.isEmpty())
        return;
    m_settings.values().includeSubfolders = subfolders;
    m_settings.values().lastFolder = folder;
    QStringList problems;
    try {
        saveSettings(m_settings.values());  // at once, so a program that is killed later still knows the answer
    } catch (const FileError &error) {
        problems += translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The settings could not be written ({reason})."), {{"reason", error.message()}});
    }
    addVideos({}, {folder}, problems);
}

void MainWindow::askFiles()
{
    const QSet<QString> extensions = videoExtensions();
    QStringList patterns;
    for (const QString &extension : extensions)
        patterns += u'*' + extension;
    patterns.sort();
    const QStringList files = askOpenFiles(this, {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Add videos")), m_settings.values().lastFolder,
                                                  translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Videos ({patterns});;All files (*)"), {{"patterns", patterns.join(u' ')}}), u"add_videos"_s});
    if (files.isEmpty())
        return;
    m_settings.values().lastFolder = QFileInfo(files.front()).path();
    QStringList videos;  // a file that is no video is left out without a word, as in a folder
    std::copy_if(files.begin(), files.end(), std::back_inserter(videos), [&extensions](const QString &file) { return extensions.contains(extensionOf(file)); });
    addVideos(videos, {});
}

void MainWindow::askAddresses()
{
    const std::optional<QString> text = askLines(this, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Add URL")),
                                                 translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Web addresses of videos, one per line (http, https, ftp, …):")));
    if (!text)
        return;
    std::vector<Video> addresses;
    QStringList problems;
    for (const QString &each : text->split(u'\n')) {
        const QString line = each.trimmed();
        if (line.isEmpty())
            continue;
        if (const std::optional<Video> address = webAddress(line))
            addresses.push_back(*address);
        else
            problems += translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{address}: not a web address of a video"), {{"address", shortened(line)}});
    }
    addVideos({}, {}, problems, addresses);
}

void MainWindow::importList()
{
    const QString name = askOpenFile(this, {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Import a list of videos")), m_settings.values().lastFolder, translated(ListFiles), u"import_list"_s});
    if (!name.isEmpty())
        importListFrom(name);
}

void MainWindow::importListFrom(const QString &name)
{
    QFile file(name);
    if (!file.open(QIODevice::ReadOnly)) {
        showMessage({translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The list could not be read ({value})"), {{"value", reasonOf(file)}})});
        return;
    }
    QString text = disk::textOf(file.readAll());
    if (text.startsWith(QChar::ByteOrderMark))  // a list written on Windows often starts with one
        text.remove(0, 1);
    text.replace(u'\r', u'\n');
    QStringList files;
    std::vector<Video> addresses;
    QStringList problems;
    for (const QString &each : text.split(u'\n')) {
        const QString line = each.trimmed();
        if (line.isEmpty())
            continue;
        if (const std::optional<Video> address = webAddress(line))
            addresses.push_back(*address);
        else if (disk::isFile(line))
            files += line;
        else
            problems += translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{shortened}: not found"), {{"shortened", shortened(line)}});
    }
    if (files.isEmpty() && addresses.empty() && problems.isEmpty()) {
        showMessage({translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{name} holds no videos"), {{"name", QDir::toNativeSeparators(name)}})});
        return;
    }
    addVideos(files, {}, problems, addresses);
}

void MainWindow::exportList()
{
    const QString own = u"videos.txt"_s;
    const QString folder = m_settings.values().lastFolder;
    const QString name = askSaveFile(this, {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Export the list of videos")),
                                            folder.isEmpty() ? own : paths::joined(folder, own), translated(ListFiles), u"export_list"_s});
    if (!name.isEmpty())
        exportListTo(name);
}

void MainWindow::exportListTo(const QString &name)
{
    QString text;
    for (const Video &video : m_list->videos())
        text += video.shown() + u'\n';
    QFile file(name);
    const QByteArray bytes = disk::bytesOf(text);  // every name as it stands on the disk
    if (!file.open(QIODevice::WriteOnly | QIODevice::Text) || file.write(bytes) < 0 || !file.flush()) {
        showMessage({translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The list could not be written ({value})"), {{"value", reasonOf(file)}})});
        return;
    }
    showMessage({translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "List written: {name}"), {{"name", QDir::toNativeSeparators(name)}})});
}

void MainWindow::addVideos(const QStringList &files, const QStringList &folders, QStringList problems, const std::vector<Video> &addresses)
{
    const FileList found = collectVideos(files, folders, m_settings.values().includeSubfolders, videoExtensions());
    std::vector<Video> videos;
    for (const QString &path : found.videos)
        videos.push_back(Video::file(path));
    videos.insert(videos.end(), addresses.begin(), addresses.end());
    const std::vector<Video> added = m_list->add(videos);
    showMessage(problems + found.problems);
    readLengths(added);
}

void MainWindow::readLengths(const std::vector<Video> &videos)
{
    constexpr int Fewest = 2;  // so the list fills while a run takes the rest
    std::erase_if(m_lengthRuns, [](const QPointer<BackgroundRun> &run) { return !run; });
    if (videos.empty())
        return;
    const BackgroundRun::Work<VideoInfo> work = [](const Video &video, BackgroundRun &run) { return probeVideo(video, run.signal()); };
    BackgroundRun *run = BackgroundRun::make<VideoInfo>(videos, work, std::max(Fewest, m_settings.values().parallelVideos), this, [this](const JobResult<VideoInfo> &result) {
        if (result.cancelled)
            return;
        m_list->showLength(result.video.text(), result.value ? std::optional(result.value->durationSeconds) : std::nullopt, result.error);
        if (result.video.isWeb() && result.value && result.value->fileSize)
            m_list->showFileSize(result.video.text(), *result.value->fileSize);
    });
    m_lengthRuns.emplace_back(run);
    run->start();
}

MainWindow::Dropped MainWindow::droppedBy(const QDropEvent &event) const
{
    Dropped dropped;
    if (isRunning())  // the videos of a run are fixed
        return dropped;
    for (const QUrl &url : event.mimeData()->urls()) {
        if (const QString path = droppedFile(url); !path.isEmpty())
            dropped.paths += path;
        else if (const std::optional<Video> address = webAddress(QString::fromUtf8(url.toEncoded())); address && !url.isLocalFile())
            dropped.addresses.push_back(*address);
        else
            dropped.foreign += translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{address}: not a file or folder on this computer"), {{"address", shortened(url.toDisplayString())}});
    }
    return dropped;
}

void MainWindow::dragEnterEvent(QDragEnterEvent *event)
{
    if (droppedBy(*event).isEmpty()) {
        event->ignore();
        return;
    }
    event->acceptProposedAction();
    m_list->showDropMark(true);
}

void MainWindow::dragLeaveEvent(QDragLeaveEvent *)
{
    m_list->showDropMark(false);
}

void MainWindow::dropEvent(QDropEvent *event)
{
    m_list->showDropMark(false);
    const Dropped dropped = droppedBy(*event);
    if (dropped.isEmpty()) {
        event->ignore();
        return;
    }
    event->acceptProposedAction();
    const QSet<QString> extensions = videoExtensions();
    QStringList files;
    QStringList folders;
    QString opened;  // where the next window for a file opens: the first that is really there
    for (const QString &path : dropped.paths) {
        const bool isFolder = disk::isFolder(path);
        const QString around = isFolder ? path : QFileInfo(path).path();
        if (opened.isEmpty() && disk::exists(path) && !disk::hasOldLetters(around))  // which that window cannot open
            opened = around;
        if (isFolder)
            folders += path;
        else if (extensions.contains(extensionOf(path)))
            files += path;
    }
    if (!opened.isEmpty())
        m_settings.values().lastFolder = opened;
    addVideos(files, folders, dropped.foreign, dropped.addresses);
}

void MainWindow::pressSort(VideoList::SortBy by)
{
    // Up, then down, then off
    const std::optional<VideoList::Sort> now = m_list->sort();
    if (!now || now->by != by)
        m_list->setSort(VideoList::Sort{by, true});
    else if (now->isUpwards)
        m_list->setSort(VideoList::Sort{by, false});
    else
        m_list->setSort({});
    showSortButtons();
}

void MainWindow::showSortButtons()
{
    const std::optional<VideoList::Sort> now = m_list->sort();
    const auto showOne = [&now](QPushButton *sort, VideoList::SortBy by, const char *name) {
        const bool isUsed = now && now->by == by;
        sort->setText(translated(name) + u' ' + (!isUsed ? u'↕' : now->isUpwards ? u'↑' : u'↓'));
        sort->setChecked(isUsed);
        paintSortButton(sort);
    };
    showOne(m_sortName, VideoList::SortBy::Name, QT_TRANSLATE_NOOP("ChronoThumbnails", "Name"));
    showOne(m_sortDate, VideoList::SortBy::Date, QT_TRANSLATE_NOOP("ChronoThumbnails", "Date"));
}

void MainWindow::showIcons()
{
    constexpr int MoveSize = 14;
    const auto colourOf = [this](const QPushButton *each) { return palette().color(each->isEnabled() ? QPalette::Active : QPalette::Disabled, QPalette::ButtonText); };
    const int size = scaledSize(MoveSize);
    for (const auto &[move, made] : m_moves) {
        made->setIcon(moveIcon(Move(move), colourOf(made), size, devicePixelRatioF()));
        made->setIconSize(QSize(size, size));
    }
    m_cogwheel->setIcon(cogwheelIcon(colourOf(m_cogwheel), m_cogwheel->iconSize().width(), devicePixelRatioF()));
}

void MainWindow::showButtons()
{
    const bool isFree = !isRunning();
    const bool hasRows = !m_list->isEmpty();
    for (QWidget *widget : std::initializer_list<QWidget *>{m_addFolders, m_addFiles, m_addAddresses, m_import, m_profiles, m_preferences, m_cogwheel, m_parallel})
        widget->setEnabled(isFree);
    for (QWidget *widget : std::initializer_list<QWidget *>{m_clear, m_start, m_sortName, m_sortDate, m_sortLabel})
        widget->setEnabled(isFree && hasRows);
    for (const auto &[move, made] : m_moves)
        made->setEnabled(isFree && m_list->hasSelection() && !m_list->sort());
    m_remove->setEnabled(isFree && m_list->hasSelection());
    m_clearCompleted->setEnabled(isFree && m_list->hasCompleted());
    m_export->setEnabled(hasRows);  // it only reads the rows
    m_stop->setEnabled(!isFree && !m_run->isCancelled());
    m_count->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Items: {topLevelItemCount}"), {{"topLevelItemCount", QString::number(m_list->topLevelItemCount())}}));
    showIcons();
}

void MainWindow::showMessage(const QStringList &lines)
{
    m_messageLines = lines;
    m_messageLines.removeAll(QString());
    m_message->setText(m_messageLines.join(u'\n'));
    m_message->setVisible(!m_messageLines.isEmpty());
}

void MainWindow::addMessage(const QStringList &lines)
{
    showMessage(m_messageLines + lines);
}

void MainWindow::start()
{
    const LoadedProfile loaded = loadProfile(m_profiles->currentText());
    showMessage(loaded.problems);
    const std::vector<Video> videos = m_list->videos();  // finished ones too: Clear Completed takes those out
    m_run = new SheetRun(videos, loaded.profile, m_settings.values().program, m_settings.values().parallelVideos, this);
    connect(m_run, &SheetRun::phaseChanged, this, [this, count = int(videos.size())](SheetRun::Phase phase) {
        switch (phase) {
        case SheetRun::Phase::Cleaning:
            m_progressLabel->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Progress: looking for sheets whose video is gone…")));
            break;
        case SheetRun::Phase::Videos:  // only now, so a cancel before it leaves the marks of earlier runs
            m_progressLabel->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Progress")));
            m_list->showReady();
            m_progress->setRange(0, count);
            m_progress->setValue(0);
            break;
        case SheetRun::Phase::Combining:
            m_progressLabel->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Progress: combining the sheets into one picture…")));
            break;
        }
    });
    connect(m_run, &SheetRun::videoStarted, m_list, &VideoList::showBusy);
    connect(m_run, &SheetRun::videoProgress, m_list, &VideoList::showProgress);
    connect(m_run, &SheetRun::videoFinished, this, &MainWindow::videoFinished);
    connect(m_run, &SheetRun::told, this, &MainWindow::addMessage);
    connect(m_run, &SheetRun::finished, this, &MainWindow::runFinished);
    m_list->setLocked(true);
    showButtons();
    m_run->start();
}

void MainWindow::videoFinished(const JobResult<SheetResult> &result)
{
    const QString video = result.video.text();
    if (result.value) {
        const SheetResult &made = *result.value;
        QStringList files;
        for (const QString &file : made.sheets)
            files += QDir::toNativeSeparators(file);
        m_list->showDone(video, made.skipped, files, made.notes);
        if (!made.notes.isEmpty()) {  // one line per video; every note is on the hover of its mark
            const int more = int(made.notes.size()) - 1;
            const QString first = made.notes.front();
            addMessage({more == 0 ? first
                                  : filled(translatedCount("{note} (and {count} more)", QT_TRANSLATE_N_NOOP("ChronoThumbnails", "{note} (and {count} more)"), more), {{"note", first}})});
        }
    } else if (result.cancelled) {
        m_list->showCancelled(video);
    } else {
        m_list->showFailed(video, result.error);
    }
    m_progress->setValue(m_progress->value() + 1);
}

void MainWindow::runFinished()
{
    m_run->deleteLater();
    m_run.clear();
    m_progressLabel->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Progress")));
    m_list->setLocked(false);
    m_list->showUnstartedAgain();
    showButtons();
}

bool MainWindow::askToAbort()
{
    m_run->hold();
    const CDialogBox::Button abort(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Yes, abort")));
    const CDialogBox::Button goOn(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Continue processing")));
    CDialogBox question(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Stop")),
                        translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Are you sure you want to abort the running process?")), CDialogBox::Type::Confirmation, {abort, goOn}, this);
    question.setDefaultButton(goOn);
    question.setEscapeButton(goOn);  // a stray key throws nothing away
    const bool isAborted = question.ask() == abort;
    if (!m_run)  // it ended by itself meanwhile: the work that was going on was let go
        return isAborted;
    isAborted ? m_run->cancel() : m_run->goOn();
    return isAborted;
}

void MainWindow::stop()
{
    if (m_run && askToAbort())
        showButtons();
}

void MainWindow::leave()
{
    m_isLeaving = true;
    if (m_run)
        m_run->cancel();
    if (m_preferencesWindow)
        m_preferencesWindow->closeWithoutAsking();
    close();
    QApplication::exit(0);  // ends every event loop, without a question of any window
}

void MainWindow::changeEvent(QEvent *event)
{
    QMainWindow::changeEvent(event);
    if (event->type() == QEvent::PaletteChange && m_parallel) {
        showIcons();
        showSortButtons();
    }
}

void MainWindow::closeEvent(QCloseEvent *event)
{
    using namespace std::chrono_literals;
    if (m_run && !m_run->isCancelled() && !askToAbort() && m_run) {
        event->ignore();
        return;
    }
    if (m_run)
        m_run->wait(30s);  // it stops its calls to ffmpeg
    const auto last = std::chrono::steady_clock::now() + 5s;
    for (const QPointer<BackgroundRun> &run : m_lengthRuns) {
        if (run)
            run->cancel();
    }
    for (const QPointer<BackgroundRun> &run : m_lengthRuns) {
        if (run)
            run->wait(std::max(0ms, std::chrono::duration_cast<std::chrono::milliseconds>(last - std::chrono::steady_clock::now())));
    }
    m_settings.values().lastProfile = m_profiles->currentText();
    m_settings.values().itemColumns = m_list->widths();
    try {
        saveSettings(m_settings.values());
    } catch (const FileError &error) {
        if (!m_isLeaving)
            tell(this, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Preferences")),
                 translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The settings could not be written ({reason}); the window sizes and the last profile are not kept."), {{"reason", error.message()}}));
    }
    QMainWindow::closeEvent(event);
}

}  // namespace thumbnails
