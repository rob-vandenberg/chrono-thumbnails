// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/video_names.h"

// --- Version ------------------------------------------------------------
// video_names.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

const QStringList &knownExtensions()
{
    static const QStringList known =
        u".3g2 .3gp .asf .avi .divx .dv .f4v .flv .m2t .m2ts .m2v .m4v .mkv .mod .mov .mp4 .mpe .mpeg .mpg .mts .mxf .ogm "
        ".ogv .qt .rm .rmvb .tod .ts .vob .webm .wmv .wtv"_s.split(u' ');
    return known;
}

QString extensionOf(const QString &name)
{
    const qsizetype dot = name.lastIndexOf(u'.');
    return dot > 0 ? name.mid(dot).toLower() : QString();
}

QSet<QString> chosenExtensions(const QString &text)
{
    const QSet<QString> known(knownExtensions().begin(), knownExtensions().end());
    QSet<QString> picked;
    for (const QString &part : text.toLower().simplified().split(u' ', Qt::SkipEmptyParts))
        picked.insert(part.startsWith(u'.') ? part : u'.' + part);
    picked.intersect(known);
    return picked.isEmpty() ? known : picked;
}

QString extensionsText(const QSet<QString> &extensions)
{
    QStringList chosen;
    for (const QString &extension : knownExtensions()) {
        if (extensions.contains(extension))
            chosen.append(extension);
    }
    return chosen.join(u' ');
}

bool formatHoldsSource(const QString &format)
{
    return format == "jpg"_L1 || format == "png"_L1;
}

}  // namespace thumbnails
