// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/preferences_window.h"

#include "chrono/dialog/c_window_blocker.h"
#include "chrono/icon_button/c_icon_button.h"
#include "chrono/look/program_scale.h"
#include "chrono/preview_panel/c_preview_panel.h"
#include "core/texts.h"
#include "core/video_names.h"
#include "drawing/sheet_job.h"
#include "ui/background_run.h"
#include "ui/drawing_pane.h"
#include "ui/language_switch.h"
#include "ui/own_windows.h"
#include "ui/profile_page.h"
#include "ui/profile_row.h"
#include "ui/profile_store.h"
#include "ui/window_settings.h"

#include <QBoxLayout>
#include <QCloseEvent>
#include <QPushButton>
#include <QShortcut>

// --- Version ------------------------------------------------------------
// preferences_window.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

const QString PlaceKey = u"settings-window"_s;

// The line Profiles in the list: it shows its first page, so it has none of its own
class ProfilesSection : public CSettingsSection {
public:
    ProfilesSection()
    {
        showTranslated(this, [this] { emit titleChanged(); });
    }
    QString title() const override { return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Profiles")); }
    void restoreDefaults() override {}
    bool canRestoreDefaults() const override { return false; }
    bool hasChanges() const override { return false; }
    void save() override {}
    void revert() override {}
};

// The width of the drawing the first time: what the Python version kept, in pixels at 100 %, or its own. The panel keeps it in lines
// of text
void takeOverDrawingWidth(QSettings &windows, int width, const QWidget *window)
{
    const QString key = u"drawing-width"_s;
    constexpr int OwnWidth = 320;
    if (!windows.contains(key))
        windows.setValue(key, (width > 0 ? width : OwnWidth) * chrono::programScale() / 100.0 / window->fontMetrics().height());
}

}  // namespace

PreferencesWindow::PreferencesWindow(ProgramSettings &settings, CUpdater *updater, const QString &profile, std::function<void()> resetAll, QWidget *parent)
    : CPreferencesWindow(u"Chrono Thumbnails"_s, &settings.windows(), QSize(1020, 600), QSize(760, 600), parent)
    , m_settings(settings)
    , m_store(new ProfileStore(profile))
    , m_part(new ProgramPart(settings))
    , m_general(settings, *m_part, updater, std::move(resetAll))
    , m_shortcuts(settings)
    , m_row(new ProfileRow(*m_store, settings))
    , m_drawing(new DrawingPane(settings.values().sketchSeconds, settings.values().sketchShape))
    , m_drawingKey(new QShortcut(this))
{
    setAttribute(Qt::WA_DeleteOnClose);
    addPart(m_store);
    addPart(m_part);
    importButton()->hide();
    exportButton()->hide();
    takeOverDrawingWidth(settings.windows(), settings.values().sketchWidth, this);

    addSection(new CGeneralSection(m_general));
    const int profiles = addSection(new ProfilesSection);
    m_firstProfilePage = profiles + 1;
    for (const char *page : profilePages())
        addSection(new ProfilePage(page, *m_store, m_row->drawingButton(), settings.windows()), profiles);
    for (const char *page : {"Files", "Extra files", "Program"}) {
        auto *section = new ProgramPage(page, settings);
        connect(section, &ProgramPage::refused, this, [this](const QString &text) { setMessage(text, text); });
        addSection(section);
    }
    CKeyboardShortcutsSection::addTo(*this, m_shortcuts);
    pageColumn()->insertWidget(0, m_row);
    pageColumn()->setSpacing(0);

    const auto say = [this](const QString &text) { setMessage(text, text); };
    connect(m_row, &ProfileRow::message, this, say);
    connect(m_store, &ProfileStore::shownChanged, this, [this, say] {
        say(m_store->problems());
        showPreviewButton();
        draw();
    });
    connect(m_store, &ProfileStore::valueChanged, this, &PreferencesWindow::draw);
    const auto tellNotSaved = [this, say](const QString &text) {
        say(text);
        thumbnails::tell(this, windowTitle(), text);
    };
    connect(m_store, &ProfileStore::notSaved, this, tellNotSaved);
    connect(m_part, &ProgramPart::notSaved, this, tellNotSaved);
    connect(this, &CSectionsWindow::currentSectionChanged, this, &PreferencesWindow::showSection);
    connect(m_row->drawingButton(), &QAbstractButton::toggled, this, &PreferencesWindow::draw);
    connect(m_drawing, &DrawingPane::sampleChanged, this, [this] {
        m_settings.values().sketchSeconds = m_drawing->seconds();
        m_settings.values().sketchShape = m_drawing->shape();
        draw();
    });
    connect(m_drawing, &DrawingPane::previewAsked, this, [this] {
        QStringList patterns;
        for (const QString &extension : knownExtensions())
            patterns += u'*' + extension;
        patterns.sort();
        const QString video = askOpenFile(this, {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Preview a video")), m_settings.values().lastFolder,
                                                 translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Videos ({patterns});;All files (*)"), {{"patterns", patterns.join(u' ')}}),
                                                 u"preview_video"_s});
        if (!video.isEmpty())
            preview(video);
    });
    connect(m_drawingKey, &QShortcut::activated, this, [this] {
        if (profilePage() && m_store->shown())
            m_row->drawingButton()->click();
    });
    connect(&m_settings, &ProgramSettings::shortcutsKept, this, &PreferencesWindow::takeKeys);
    showTranslated(this, [this] { draw(); });
    takeKeys();
    QStringList problems = settings.values().problems;
    if (!m_store->problems().isEmpty())
        problems += m_store->problems();
    say(problems.join(u'\n'));
    takeOverOldPlace(this, settings.windows(), u"old/settings_window"_s, PlaceKey);
}

PreferencesWindow::~PreferencesWindow()
{
    if (m_previewRun)
        m_previewRun->cancel();
}

void PreferencesWindow::showAt(Page page)
{
    setCurrentSection(page == Page::General ? 0 : m_firstProfilePage);
    showSection();
    CWindowBlocker::show(this);  // the list of videos waits for it
}

ProfilePage *PreferencesWindow::profilePage() const
{
    return dynamic_cast<ProfilePage *>(shownSection());
}

void PreferencesWindow::showSection()
{
    ProfilePage *page = profilePage();
    m_row->setVisible(page);
    if (page)
        page->take(m_drawing);  // its panel opens by itself, and makes the window wider by it
    draw();
}

void PreferencesWindow::draw()
{
    const ProfilePage *page = profilePage();
    if (page && page->panel()->isOpen())
        m_drawing->draw(m_store->shown(), qstrcmp(page->page(), "Moments") == 0);
}

void PreferencesWindow::takeKeys()
{
    const Shortcuts &shortcuts = m_settings.values().shortcuts;
    m_drawingKey->setKeys(keysOf(shortcuts, u"drawing"_s));
    setKeys({.search = {}, .previous = keysOf(shortcuts, u"previous_section"_s), .next = keysOf(shortcuts, u"next_section"_s)});
}

void PreferencesWindow::showPreviewButton()
{
    m_drawing->allowPreview(m_store->shown() && !m_previewRun);
}

void PreferencesWindow::preview(const QString &video)
{
    if (!m_store->shown() || m_previewRun)
        return;
    const BackgroundRun::Work<PreviewedSheet> work = [profile = *m_store->shown()](const Video &one, BackgroundRun &run) {
        SheetPlan plan = planSheets(one, profile, run.signal());
        plan.sheets.erase(plan.sheets.begin() + 1, plan.sheets.end());  // the first sheet only, as the drawing shows it
        PreviewedSheet made{{}, plan.sheets.front().layout.grid};
        drawSheets(plan, run.signal(), [&run, &one](int done, int total) { emit run.progress(one.text(), done, total); },
                   [&made](const Sheet &sheet) { made.image = sheet.image; });
        return made;
    };
    m_previewRun = BackgroundRun::make<PreviewedSheet>({Video::file(video)}, work, 1, this, [this](const JobResult<PreviewedSheet> &result) {
        if (result.value) {
            m_drawing->showProgress({});
            delete m_previewWindow;
            m_previewWindow = new PreviewWindow(*result.value, result.video.name(), m_settings.windows(), this);
            m_previewWindow->show();
        } else if (!result.cancelled) {
            m_drawing->showProgress(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The preview could not be made: {error}"), {{"error", result.error}}));
        }
    });
    connect(m_previewRun, &BackgroundRun::progress, this, [this](const QString &, int done, int total) {
        m_drawing->showProgress(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Frame {done} of {total}…"),
                                           {{"done", QString::number(done)}, {"total", QString::number(total)}}));
    });
    connect(m_previewRun, &BackgroundRun::allDone, this, [this] {
        m_previewRun.clear();
        showPreviewButton();
    });
    setMessage({});
    m_drawing->showProgress(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Reading the video…")));
    showPreviewButton();
    m_previewRun->start();
}

void PreferencesWindow::closeEvent(QCloseEvent *event)
{
    CPreferencesWindow::closeEvent(event);
    if (!event->isAccepted())
        return;
    if (m_previewRun)
        m_previewRun->cancel();
    m_settings.keepQuietly();  // the sample video of the drawing
    emit closed(m_store->followed().value_or(QString()));
}

}  // namespace thumbnails
