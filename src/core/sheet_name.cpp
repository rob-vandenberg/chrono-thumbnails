// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/sheet_name.h"

#include "core/header_text.h"
#include "core/paths.h"

#include <QDir>
#include <QRegularExpression>

// --- Version ------------------------------------------------------------
// sheet_name.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

namespace {

QString digits(int number, int count)
{
    return QString::number(number).rightJustified(count, u'0');
}

QString checked(const QString &name, const QString &what, bool windows)
{
    const QString problem = nameProblem(name, windows);
    if (!problem.isEmpty())
        throw SheetNameError(filled(problem, {{"what", what}, {"name", name}}));
    return name;
}

bool isWindowsDevice(const QString &name)
{
    static const QRegularExpression device(u"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]) *$"_s, QRegularExpression::CaseInsensitiveOption);
    return device.match(name.section(u'.', 0, 0)).hasMatch();
}

}  // namespace

QString nameProblem(const QString &name, bool windows)
{
    if (name.trimmed().isEmpty())
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{what} \"{name}\" is empty"));
    if (name == "."_L1 || name == ".."_L1)
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{what} \"{name}\" is no name"));
    if (name.contains(u'/') || name.contains(QChar(0)))
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{what} \"{name}\" holds a slash"));
    if (!windows)
        return {};
    for (const QChar character : name) {
        if (UnsafeInNames.contains(character) || character < u' ')
            return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{what} \"{name}\" holds a character Windows does not allow ({characters})"),
                              {{"characters", UnsafeInNames.toString()}});
    }
    if (name.endsWith(u'.') || name.endsWith(u' '))
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{what} \"{name}\" ends with a dot or a space, which Windows does not allow"));
    if (isWindowsDevice(name))
        return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{what} \"{name}\" is a name Windows keeps for a device"));
    return {};
}

QString combinedName(const Video &first, const QString &firstSheet)
{
    const QString folder = first.isWeb() ? QString() : paths::nameOf(first.folder());
    if (!folder.isEmpty())
        return folder;
    const QString ofSheet = paths::nameOf(paths::folderOf(firstSheet));
    return ofSheet.isEmpty() ? u"all"_s : ofSheet;
}

QString runFolderName(int number)
{
    return "Run_"_L1 + digits(number, 6);
}

QStringList jobFolderNames(const QString &base)
{
    return {base, paths::stemOf(base), base + "_folder"_L1};
}

QStringList preservedFolders(const QString &video, const QString &mount)
{
    const QString folder = paths::folderOf(video);
    if (!mount.isEmpty() && paths::isInside(folder, mount))
        return paths::partsBelow(folder, mount);
    return folder.mid(paths::rootOf(folder).size()).split(u'/', Qt::SkipEmptyParts);
}

QString baseFolder(const QString &video, const NamingRules &rules, const QString &mount)
{
    const QString ownFolder = paths::folderOf(video);
    if (!rules.ownFolder)
        return ownFolder;
    if (rules.ownFolder->trimmed().isEmpty())
        throw SheetNameError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Save sheets in this folder is on, but no folder is chosen in The folder for the sheets (Files)")));
    QString folder = QDir::fromNativeSeparators(*rules.ownFolder);
    if (!paths::isAbsolute(folder))
        throw SheetNameError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "The folder for the sheets \"{own_folder}\" is no full path"), {{"own_folder", *rules.ownFolder}}));
    folder = QDir::cleanPath(folder);
    if (rules.preserveFolders && !paths::isInside(ownFolder, folder)) {  // a video already in that folder is not rebuilt there
        for (const QString &part : preservedFolders(video, mount))
            folder = paths::joined(folder, checked(part, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Preserve folders structure: the folder")), rules.windows));
    }
    return folder;
}

QString sheetFolder(const QString &base, const std::optional<QString> &runFolder, const std::optional<QString> &jobFolder, bool windows)
{
    QString folder = base;
    if (runFolder)
        folder = paths::joined(folder, checked(*runFolder, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the run's folder")), windows));
    if (jobFolder)
        folder = paths::joined(folder, checked(*jobFolder, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the job's folder")), windows));
    return folder;
}

QString sheetBase(const QString &video, const NamingRules &rules, const QString &tag)
{
    const QString name = paths::nameOf(video);
    const QString filePart = (rules.removeExtension ? paths::stemOf(name) : name) + tag;
    const QString folderPart = paths::nameOf(paths::folderOf(video));
    if (folderPart.isEmpty() || folderPart == "."_L1 || rules.naming == Naming::VideoName)
        return filePart + rules.suffix;
    return (rules.naming == Naming::FolderName ? folderPart : folderPart + u'_' + filePart) + rules.suffix;
}

QString partText(int part)
{
    return part == 0 ? QString() : "_multi."_L1 + digits(part, 4);
}

QString partStamp(int part, int parts)
{
    return part == 0 ? QString() : u'[' + digits(part, 3) + " / "_L1 + digits(parts, 3) + u']';
}

QString schemeNumbered(const QString &base, int number)
{
    return base + u'_' + digits(number, 4);
}

QString sheetFileName(const QString &base, std::optional<int> number, const NamingRules &rules)
{
    const QString full = number ? base + "_(COPY_"_L1 + digits(*number, 4) + u')' : base;
    return checked(full + u'.' + rules.extension, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "the sheet's name")), rules.windows);
}

QString standInPath(const Video &video, const NamingRules &rules, const QString &internetFolder)
{
    if (!video.isWeb())
        return video.text();
    if (rules.ownFolder)
        return paths::joined(QDir::fromNativeSeparators(*rules.ownFolder), video.safeName());
    if (internetFolder.trimmed().isEmpty())
        throw SheetNameError(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "a video by web address is saved in The folder for the sheets (Files, Preferences) or in the \"Internet\" folder of the settings folder, and neither is set")));
    return paths::joined(QDir::fromNativeSeparators(internetFolder), video.safeName());
}

QString frameBase(const QString &sheet, int index, std::optional<double> seconds)
{
    const QString base = sheet + u'.' + digits(index, 4);
    return seconds ? base + " - "_L1 + clockText(*seconds).replace(u':', u'-') : base;
}

QString combinedBase(const QString &folderName, int pack)
{
    const QString name = u'_' + folderName + ".all"_L1;
    return pack == 0 ? name : name + "_pack."_L1 + digits(pack, 4);
}

}  // namespace thumbnails
