// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "engine/sheet_files.h"

#include "config/choices.h"
#include "config/settings_folder.h"
#include "core/disk_files.h"
#include "core/paths.h"
#include "core/video_names.h"

#include <QDir>
#include <QFileInfo>
#include <QHash>
#include <QStorageInfo>
#include <QUuid>

#include <filesystem>
#include <mutex>

#ifdef Q_OS_UNIX
#include <sys/stat.h>
#endif

// --- Version ------------------------------------------------------------
// sheet_files.cpp 4.0.163

// --- Version history ----------------------------------------------------
// v4.0.163: File names in the letters of an old system work on Linux
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

QString shown(const QString &path)
{
    return QDir::toNativeSeparators(path);
}

#ifdef Q_OS_UNIX
bool isMountPoint(const QString &folder)
{
    struct stat own;
    struct stat above;
    if (lstat(disk::bytesOf(folder).constData(), &own) != 0 || S_ISLNK(own.st_mode))
        return false;
    if (lstat(disk::bytesOf(folder + "/.."_L1).constData(), &above) != 0)
        return false;
    return own.st_dev != above.st_dev || own.st_ino == above.st_ino;
}
#endif

}  // namespace

void refuseSaving(const QString &folder, const QString &reason)
{
    throw FileError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the sheet could not be saved in {folder} ({value})"), {{"folder", shown(folder)}, {"value", reason}}));
}

NamingRules namingRules(const FieldValues &program, bool windows)
{
    NamingRules rules;
    if (program.flag("own_folder_on"_L1))
        rules.ownFolder = QDir::fromNativeSeparators(program.text("own_folder"_L1));
    rules.preserveFolders = program.flag("preserve_folders"_L1);
    rules.folderPerRun = program.flag("folder_per_run"_L1);
    rules.folderPerJob = program.flag("folder_per_job"_L1);
    const QString naming = program.text("naming"_L1);
    rules.naming = naming == "default"_L1 ? Naming::VideoName : naming == "folder_name"_L1 ? Naming::FolderName : Naming::FolderAndFile;
    rules.removeExtension = program.flag("remove_video_extension"_L1);
    if (program.flag("custom_suffix_on"_L1))
        rules.suffix = program.text("custom_suffix"_L1);
    rules.numbered = alwaysNumbered(program);
    rules.preventCollisions = preventCollisions(program);
    rules.extension = program.text("output_format"_L1);
    rules.sourceKept = formatHoldsSource(rules.extension);
    rules.windows = windows;
    return rules;
}

QString mountOf(const QString &path)
{
    QString folder = disk::isFolder(path) ? path : paths::folderOf(path);
#ifdef Q_OS_UNIX
    while (!isMountPoint(folder) && paths::folderOf(folder) != folder)
        folder = paths::folderOf(folder);
    return folder;
#else
    while (!disk::exists(folder) && paths::folderOf(folder) != folder)
        folder = paths::folderOf(folder);
    const QStorageInfo disk(folder);
    return disk.isValid() ? disk.rootPath() : paths::rootOf(path);
#endif
}

QString runFolderFor(const QString &parent, const RunStart &started)
{
    static std::mutex mutex;
    static QHash<QString, QString> chosen;  // by the folder they lie in, for the run below
    static RunStart run;
    const std::lock_guard lock(mutex);
    if (run != started) {
        chosen.clear();
        run = started;
    }
    if (const auto known = chosen.constFind(parent); known != chosen.constEnd())
        return *known;
    int number = 1;
    while (number <= LastRun && disk::exists(paths::joined(parent, runFolderName(number))))
        ++number;
    if (number > LastRun)
        throw SheetNameError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{parent} holds a folder of every run number up to {LAST_RUN}"),
                                        {{"parent", shown(parent)}, {"LAST_RUN", QString::number(LastRun)}}));
    return *chosen.insert(parent, runFolderName(number));
}

QString jobFolderFor(const QString &folder, const QString &base)
{
    const QStringList names = jobFolderNames(base);
    for (const QString &name : names) {
        if (!disk::isFile(paths::joined(folder, name)))
            return name;
    }
    return names.last();
}

SheetPlace sheetPlace(const QString &video, const NamingRules &rules, const RunStart &started, const std::vector<int> &parts, const QString &tag)
{
    const QString base = sheetBase(video, rules, tag);
    const QString outer = baseFolder(video, rules, mountOf(video));
    std::optional<QString> run;
    if (rules.folderPerRun)
        run = runFolderFor(outer, started);
    std::optional<QString> job;
    if (rules.folderPerJob)
        job = jobFolderFor(run ? paths::joined(outer, *run) : outer, base);
    SheetPlace place{sheetFolder(outer, run, job, rules.windows), {}};
    for (const int part : parts) {
        place.bases.append(base + partText(part));
        sheetFileName(place.bases.last(), {}, rules);  // a name the system does not allow fails before any frame is taken
    }
    return place;
}

QString videoSource(const Video &video)
{
    return video.isWeb() ? video.text() : shown(QDir::cleanPath(QFileInfo(video.text()).absoluteFilePath()));
}

std::optional<QStringList> existingSheets(const SheetPlace &place, const NamingRules &rules)
{
    if (rules.naming == Naming::FolderName)
        return {};
    QStringList found;
    for (const QString &base : place.bases) {
        const QString sheet = paths::joined(place.folder, sheetFileName(base, {}, rules));
        if (!disk::exists(sheet) || (disk::isFile(sheet) && disk::sizeOf(sheet) == 0))
            return {};
        found.append(sheet);
    }
    return found;
}

void makeFolder(const QString &folder)
{
    std::error_code error;
    std::filesystem::create_directories(disk::pathOf(QFileInfo(folder).absoluteFilePath()), error);
    if (!disk::isFolder(folder))
        throw FileError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the folder {folder} could not be made ({value})"),
                                   {{"folder", shown(folder)}, {"value", QString::fromLocal8Bit(error.message())}}));
}

void checkWritable(const QString &folder)
{
    disk::File file(paths::joined(folder, u".chrono-thumbnails-%1.check"_s.arg(QUuid::createUuid().toString(QUuid::Id128))));
    if (!file.open(QIODevice::WriteOnly | QIODevice::NewOnly))
        refuseSaving(folder, reasonOf(file));
    file.removeFromDisk();
}

namespace {

// What a video may do with a name it asks for: take only a free one, write over a sheet of the same video, or over any file
enum class Take { Free, OwnSheet, Any };
enum class Got { Made, Over, Taken };

class NameHolder {
public:
    static NameHolder &the()
    {
        static NameHolder holder;
        return holder;
    }

    // In one step, so two videos never decide about one name at the same time
    Got hold(const QString &path, Take mode, const QString &source, const SourceReader &readSource, bool sourceKept)
    {
        const std::lock_guard lock(m_mutex);
        if (m_held.contains(path)) {  // another video of this run is writing it
            if (mode != Take::Any)
                return Got::Taken;
            ++m_held[path];
            return Got::Over;
        }
        const Got got = stateOf(path, mode, source, readSource, sourceKept);
        if (got != Got::Taken)
            m_held.insert(path, 1);
        return got;
    }

    void letGo(const QString &path, bool removeEmpty)
    {
        const std::lock_guard lock(m_mutex);
        if (--m_held[path] <= 0)
            m_held.remove(path);
        // Only while it is still empty: another video may have saved its sheet under that name in the meantime
        if (removeEmpty && isEmptyFile(path))
            disk::File(path).removeFromDisk();
    }

private:
    static bool isEmptyFile(const QString &path)
    {
        return disk::isFile(path) && disk::sizeOf(path) == 0;
    }

    static Got stateOf(const QString &path, Take mode, const QString &source, const SourceReader &readSource, bool sourceKept)
    {
        disk::File file(path);
        if (file.open(QIODevice::WriteOnly | QIODevice::NewOnly))
            return Got::Made;
        if (!disk::exists(path) && !disk::isLink(path))
            refuseSaving(paths::folderOf(path), reasonOf(file));
        if (isEmptyFile(path))
            return Got::Made;  // it held a name in a run that was killed
        if (mode == Take::Free)
            return Got::Taken;
        if (mode == Take::Any)
            return Got::Over;
        const QString held = readSource ? readSource(path) : QString();
        if (!held.isEmpty())
            return held == source ? Got::Over : Got::Taken;
        // A format that holds no video leaves only the name to go by, so a file that is there counts as another video's
        return sourceKept ? Got::Over : Got::Taken;
    }

    std::mutex m_mutex;
    QHash<QString, int> m_held;  // how many videos write each name right now
};

}  // namespace

HeldName HeldName::take(const QString &folder, const QString &base, const NamingRules &rules, const QString &source,
                        const SourceReader &readSource, bool scheme)
{
    const auto held = [&](const QString &fileName, Take mode) -> std::optional<HeldName> {
        const QString path = paths::joined(folder, fileName);
        const Got got = NameHolder::the().hold(path, mode, source, readSource, rules.sourceKept);
        if (got == Got::Taken)
            return {};
        return HeldName(path, got == Got::Made);
    };
    if (scheme && rules.naming == Naming::FolderName) {
        for (int number = 1; number <= LastCopy; ++number) {
            if (auto name = held(sheetFileName(schemeNumbered(base, number), {}, rules), Take::Free))
                return std::move(*name);
        }
        throw SheetNameError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{folder} holds a sheet of every number up to {LAST_COPY} of the naming scheme"),
                                        {{"folder", shown(folder)}, {"LAST_COPY", QString::number(LastCopy)}}));
    }
    const Take mode = rules.numbered ? Take::Free : rules.preventCollisions ? Take::OwnSheet : Take::Any;
    if (auto name = held(sheetFileName(base, {}, rules), mode))
        return std::move(*name);
    for (int number = 1; number <= LastCopy; ++number) {
        if (auto name = held(sheetFileName(base, number, rules), mode))
            return std::move(*name);
    }
    const char *message = rules.numbered ? QT_TRANSLATE_NOOP("ChronoThumbnails", "{folder} holds a sheet of every number up to {LAST_COPY} of \"{base}\"")
        : rules.sourceKept ? QT_TRANSLATE_NOOP("ChronoThumbnails", "{folder} holds a sheet of another video under every number up to {LAST_COPY} of \"{base}\"")
                           : QT_TRANSLATE_NOOP("ChronoThumbnails", "{folder} holds a picture under every number up to {LAST_COPY} of \"{base}\"");
    throw SheetNameError(translated(message, {{"folder", shown(folder)}, {"LAST_COPY", QString::number(LastCopy)}, {"base", base}}));
}

HeldName::HeldName(HeldName &&other) noexcept
    : m_path(std::exchange(other.m_path, {}))
    , m_made(other.m_made)
    , m_saved(other.m_saved)
{
}

HeldName::~HeldName()
{
    if (!m_path.isEmpty())
        NameHolder::the().letGo(m_path, m_made && !m_saved);
}

void copyDate(const QString &video, const QString &sheet)
{
    std::error_code error;
    const auto changed = std::filesystem::last_write_time(disk::pathOf(video), error);
    if (!error)
        std::filesystem::last_write_time(disk::pathOf(sheet), changed, error);
    if (error)
        throw FileError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the video's date and time could not be set on {sheet} ({value})"),
                                   {{"sheet", shown(sheet)}, {"value", QString::fromLocal8Bit(error.message())}}));
}

}  // namespace thumbnails
