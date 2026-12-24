// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/sheet_block.h"

#include "core/gzip.h"

#include <QtEndian>

#include <stdexcept>

// --- Version ------------------------------------------------------------
// sheet_block.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;

namespace thumbnails {

using namespace objects;

namespace {

constexpr QByteArrayView Begin = "-VTXBGN-";
constexpr QByteArrayView Length = "-VTXLEN-";
constexpr QByteArrayView Finish = "-VTXEND-";
constexpr qsizetype DigitsRoom = 24;  // the end of a picture is searched this far back for the digits of the length
constexpr qsizetype Largest = 16 * 1024 * 1024;  // a larger block is damaged: a real one is a few thousand bytes
constexpr qint64 PointUnit = 3;  // the unit of a font size counted in points

QString drawing() { return u"System.Drawing, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b03f5f7f11d50a3a"_s; }
QString beans() { return u"VideoThumbnailsMaker.Beans."_s; }
// A viewer of such sheets looks its own classes up by this line together with the names
QString library() { return u"VideoThumbnailsMaker, Version=22.0.0.1, Culture=neutral, PublicKeyToken=null"_s; }
QString timesList() { return u"System.Collections.Generic.List`1[["_s + beans() + u"ChosenTimes_Shorten, "_s + library() + u"]]"_s; }

ThingPtr usualPresence()  // the same grid in every sheet, whatever grid that sheet has
{
    auto grid = std::make_shared<Thing>();
    grid->form = Thing::Form::RowOfRows;
    for (int row = 0; row < 12; ++row) {
        auto numbers = std::make_shared<Thing>();
        numbers->form = Thing::Form::NumberRow;
        for (int column = 0; column < 12; ++column)
            numbers->items.push_back(qint64(row < 4 && column < 8 ? 1 : 0));
        grid->items.push_back(numbers);
    }
    return grid;
}

ThingPtr colour(quint32 argb)
{
    return object(u"System.Drawing.Color"_s, drawing(),
                  {{u"name"_s, text(), {}}, {u"value"_s, primitive(Int64), qint64(argb)},
                   {u"knownColor"_s, primitive(Int16), qint64(0)}, {u"state"_s, primitive(Int16), qint64(2)}}, true);
}

ThingPtr number(const QString &name, qint64 value)
{
    return object(name, drawing(), {{u"value__"_s, primitive(Int32), value}}, true);
}

ThingPtr rectangle(const FrameMark &frame)
{
    return object(u"System.Drawing.Rectangle"_s, drawing(),
                  {{u"x"_s, primitive(Int32), frame.left}, {u"y"_s, primitive(Int32), frame.top},
                   {u"width"_s, primitive(Int32), frame.width}, {u"height"_s, primitive(Int32), frame.height}}, true);
}

// A list the way .NET keeps one: a row with room to spare, four places doubled until they are enough
ThingPtr arrayList(std::vector<Value> items)
{
    const qint64 used = qint64(items.size());
    size_t room = 4;
    while (room < items.size())
        room *= 2;
    items.resize(room);
    return object(u"System.Collections.ArrayList"_s, {},
                  {{u"_items"_s, objectArray(), row(std::move(items))}, {u"_size"_s, primitive(Int32), used},
                   {u"_version"_s, primitive(Int32), used}});
}

ThingPtr noTimes()
{
    auto items = std::make_shared<Thing>();
    items->form = Thing::Form::ClassRow;
    items->name = beans() + u"ChosenTimes_Shorten"_s;
    items->library = library();
    return object(timesList(), {},
                  {{u"_items"_s, ownClass(items->name + u"[]"_s, library()), items}, {u"_size"_s, primitive(Int32), qint64(0)},
                   {u"_version"_s, primitive(Int32), qint64(1)}});
}

// Every field, with our value where we have one and the usual value where we have none: the row of fields is always complete
ThingPtr bean(const QString &name, std::vector<Member> fields, const BlockValues &values)
{
    qsizetype used = 0;
    for (Member &field : fields) {
        const auto value = values.constFind(field.name);
        if (value == values.constEnd())
            continue;
        field.value = *value;
        ++used;
    }
    if (used != values.size())
        throw std::logic_error("a value for the block of a sheet has no field there");
    return object(beans() + name, library(), std::move(fields));
}

std::optional<SheetData> sheetData(const Thing &root)
{
    SheetData data;
    const auto items = [](const ThingPtr &list) -> const Thing * {
        const Value *value = list ? list->member(u"_items") : nullptr;
        const ThingPtr *row = value ? std::get_if<ThingPtr>(value) : nullptr;
        return row && *row ? row->get() : nullptr;
    };
    if (const Thing *videos = items(root.thing(u"<collection>k__BackingField")); videos && !videos->items.empty()) {
        if (const QString *video = std::get_if<QString>(&videos->items.front()))
            data.video = *video;
    }
    const ThingPtr sizes = root.thing(u"picturesSizes");
    if (!sizes)
        return data;
    const std::optional<qint64> used = sizes->whole(u"_size");
    if (!used || *used < 0)
        return {};  // a list of frames without its length: damaged
    const Thing *frames = items(sizes);
    for (size_t at = 0; frames && at < frames->items.size() && qint64(at) < *used; ++at) {
        const ThingPtr *frame = std::get_if<ThingPtr>(&frames->items[at]);
        const ThingPtr place = frame && *frame ? (*frame)->thing(u"<rect>k__BackingField") : nullptr;
        if (!place)
            continue;
        const auto x = place->whole(u"x");
        const auto y = place->whole(u"y");
        const auto width = place->whole(u"width");
        const auto height = place->whole(u"height");
        if (!x || !y || !width || !height)
            continue;  // a frame whose place is not four whole numbers is no frame
        data.frames.push_back({*x, *y, *width, *height, (*frame)->real(u"time")});
        if (data.video.isEmpty())
            data.video = (*frame)->line(u"<pathToVideo>k__BackingField");
    }
    return data;
}

}  // namespace

const std::vector<Member> &profileFields()
{
    static const std::vector<Member> fields = {
        {u"version"_s, text(), u"6.4.0.0"_s},
        {u"xTiles"_s, primitive(Int32), qint64(7)},
        {u"yTiles"_s, primitive(Int32), qint64(6)},
        {u"tileWidth"_s, primitive(Int32), qint64(359)},
        {u"tileHeight"_s, primitive(Int32), qint64(162)},
        {u"autoHeight"_s, primitive(Boolean), true},
        {u"fitScreen"_s, primitive(Boolean), false},
        {u"asOriginal"_s, primitive(Boolean), false},
        {u"force169"_s, primitive(Boolean), false},
        {u"gapWidth"_s, primitive(Int32), qint64(5)},
        {u"gapHeight"_s, primitive(Int32), qint64(5)},
        {u"specificTime"_s, primitive(Boolean), false},
        {u"specificTimestep"_s, primitive(Single), 150.0},
        {u"randomize"_s, primitive(Boolean), false},
        {u"randomizePercent"_s, primitive(Int32), qint64(10)},
        {u"cutFirst"_s, primitive(Boolean), true},
        {u"cutFirstChoice"_s, primitive(Int32), qint64(1)},
        {u"cutFirstPercents"_s, primitive(Int32), qint64(10)},
        {u"cutFirstSeconds"_s, primitive(Single), 1.0},
        {u"cutLast"_s, primitive(Boolean), true},
        {u"cutLastChoice"_s, primitive(Int32), qint64(1)},
        {u"cutLastPercents"_s, primitive(Int32), qint64(10)},
        {u"cutLastSeconds"_s, primitive(Single), 5.0},
        {u"captureFirst"_s, primitive(Boolean), true},
        {u"captureLast"_s, primitive(Boolean), true},
        {u"considerFirst"_s, primitive(Boolean), false},
        {u"considerFirstChoice"_s, primitive(Int32), qint64(0)},
        {u"considerFirstPercents"_s, primitive(Int32), qint64(10)},
        {u"considerFirstSeconds"_s, primitive(Single), 30.0},
        {u"considerLast"_s, primitive(Boolean), false},
        {u"considerLastChoice"_s, primitive(Int32), qint64(0)},
        {u"considerLastPercents"_s, primitive(Int32), qint64(10)},
        {u"considerLastSeconds"_s, primitive(Single), 30.0},
        {u"takeShotsFirstChoice"_s, primitive(Int32), qint64(1)},
        {u"takeShotsFirstTimesOftener"_s, primitive(Single), 5.0},
        {u"takeShotsFirstTimesRarely"_s, primitive(Single), 5.0},
        {u"takeShotsFirstSeconds"_s, primitive(Single), 10.0},
        {u"takeShotsLastChoice"_s, primitive(Int32), qint64(1)},
        {u"takeShotsLastTimesOftener"_s, primitive(Single), 5.0},
        {u"takeShotsLastTimesRarely"_s, primitive(Single), 5.0},
        {u"takeShotsLastSeconds"_s, primitive(Single), 10.0},
        {u"multiFiles"_s, primitive(Boolean), false},
        {u"substituteBlackFrames"_s, primitive(Boolean), false},
        {u"extendMatrixForSpecificTime"_s, primitive(Boolean), false},
        {u"createTheMainPicture"_s, primitive(Boolean), true},
        {u"specificStep"_s, primitive(Int32), qint64(60)},
        {u"specificBeg"_s, primitive(Int32), qint64(0)},
        {u"simpleMatrixOrTemplate"_s, primitive(Boolean), true},
        {u"templateNumber"_s, primitive(Int32), qint64(2)},
        {u"autoTemplateForSmallCountOfPictures"_s, primitive(Boolean), false},
        {u"autoTemplateRule"_s, primitive(Int32), qint64(0)},
        {u"drawEmptyFrames"_s, primitive(Boolean), true},
        {u"whiteBorders"_s, primitive(Boolean), false},
        {u"whiteBordersSize"_s, primitive(Int32), qint64(5)},
        {u"fullyCustomMatrix"_s, primitive(Boolean), true},
        {u"presenceArray"_s, systemClass(u"System.Int32[][]"_s), usualPresence()},
        {u"timelineDirection"_s, primitive(Int32), qint64(1)},
        {u"specificEndIsSet"_s, primitive(Boolean), false},
        {u"specificEnd"_s, primitive(Int32), qint64(0)},
        {u"bgColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"customBG"_s, primitive(Boolean), false},
        {u"customBGPath"_s, text(), u""_s},
        {u"useItFor169"_s, primitive(Boolean), false},
        {u"timeStamp"_s, primitive(Boolean), true},
        {u"timeFont"_s, ownClass(u"System.Drawing.Font"_s, drawing()), {}},
        {u"timeColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"timeContour"_s, primitive(Boolean), true},
        {u"timeContourColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"timeContourType"_s, primitive(Int32), qint64(0)},
        {u"timeOpacity"_s, primitive(Int32), qint64(100)},
        {u"timePosition"_s, primitive(Int32), qint64(2)},
        {u"grayScale"_s, primitive(Boolean), false},
        {u"animatedPNG"_s, primitive(Boolean), false},
        {u"animatedTileNum"_s, primitive(Int32), qint64(1)},
        {u"animatedDuration"_s, primitive(Int32), qint64(2)},
        {u"numberOfSections"_s, primitive(Int32), qint64(1)},
        {u"sectionDurationChoice"_s, primitive(Int32), qint64(11)},
        {u"sectionDuration"_s, primitive(Single), 1.5},
        {u"animationPatternChoice"_s, primitive(Int32), qint64(0)},
        {u"animationShowTimestamp"_s, primitive(Boolean), true},
        {u"animationDynamicTimestamp"_s, primitive(Boolean), true},
        {u"dropShadow"_s, primitive(Boolean), false},
        {u"shadowColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"shadowContour"_s, primitive(Boolean), false},
        {u"shadowContourColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"shadowOpacity"_s, primitive(Int32), qint64(100)},
        {u"shadowOffset"_s, primitive(Int32), qint64(3)},
        {u"waterMark"_s, primitive(Boolean), false},
        {u"waterMarkPath"_s, text(), u"Watermarks\\White_for_the_right_side.png"_s},
        {u"waterMarkColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"waterMarkOpacity"_s, primitive(Int32), qint64(20)},
        {u"waterMarkPosition"_s, primitive(Int32), qint64(1)},
        {u"fileDetails"_s, primitive(Boolean), true},
        {u"detailsCaptions"_s, primitive(Boolean), true},
        {u"detailsCaptionsLanguageChoice"_s, primitive(Int32), qint64(0)},
        {u"detailsFont"_s, ownClass(u"System.Drawing.Font"_s, drawing()), {}},
        {u"detailsColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"detailsPosition"_s, primitive(Int32), qint64(0)},
        {u"detailsFileName"_s, primitive(Boolean), true},
        {u"detailsFileFolder"_s, primitive(Boolean), false},
        {u"detailsFileSizeGB"_s, primitive(Boolean), false},
        {u"detailsFileSize"_s, primitive(Boolean), false},
        {u"detailsFileSizeBytes"_s, primitive(Boolean), false},
        {u"detailsResolution"_s, primitive(Boolean), true},
        {u"detailsDuration"_s, primitive(Boolean), true},
        {u"detailsVideo"_s, primitive(Boolean), false},
        {u"detailsAudio"_s, primitive(Boolean), false},
        {u"detailsSubs"_s, primitive(Boolean), false},
        {u"detailsComment"_s, primitive(Boolean), false},
        {u"detailsCommentString"_s, text(), u"Preset #1"_s},
        {u"detailsSeparateFPS"_s, primitive(Boolean), false},
        {u"cutEdges"_s, primitive(Boolean), false},
        {u"cutStyle"_s, primitive(Int32), qint64(2)},
        {u"strokeInside"_s, primitive(Boolean), true},
        {u"strokeInsideColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"strokeOutside"_s, primitive(Boolean), false},
        {u"strokeOutsideColor"_s, ownClass(u"System.Drawing.Color"_s, drawing()), {}},
        {u"hardcoded_times"_s, systemClass(timesList()), {}},
    };
    return fields;
}

const std::vector<Member> &programFields()
{
    static const std::vector<Member> fields = {
        {u"fileExt1"_s, primitive(Boolean), true},
        {u"fileExt2"_s, primitive(Boolean), true},
        {u"fileExt3"_s, primitive(Boolean), true},
        {u"fileExt4"_s, primitive(Boolean), true},
        {u"fileExt5"_s, primitive(Boolean), true},
        {u"fileExt6"_s, primitive(Boolean), true},
        {u"fileExt7"_s, primitive(Boolean), true},
        {u"fileExt8"_s, primitive(Boolean), false},
        {u"fileExt9"_s, primitive(Boolean), true},
        {u"fileExt10"_s, primitive(Boolean), true},
        {u"fileExt11"_s, primitive(Boolean), true},
        {u"fileExt12"_s, primitive(Boolean), true},
        {u"fileExt13"_s, primitive(Boolean), true},
        {u"fileExt14"_s, primitive(Boolean), true},
        {u"fileExt15"_s, primitive(Boolean), false},
        {u"fileExt16"_s, primitive(Boolean), false},
        {u"fileExt17"_s, primitive(Boolean), true},
        {u"fileExt18"_s, primitive(Boolean), true},
        {u"fileExt19"_s, primitive(Boolean), true},
        {u"fileExt20"_s, primitive(Boolean), false},
        {u"fileExt21"_s, primitive(Boolean), false},
        {u"fileExt22"_s, primitive(Boolean), false},
        {u"fileExt23"_s, primitive(Boolean), false},
        {u"fileExt24"_s, primitive(Boolean), true},
        {u"fileExt25"_s, primitive(Boolean), true},
        {u"fileExt26"_s, primitive(Boolean), false},
        {u"fileExt27"_s, primitive(Boolean), false},
        {u"fileExt28"_s, primitive(Boolean), false},
        {u"fileExt29"_s, primitive(Boolean), false},
        {u"fileExt30"_s, primitive(Boolean), false},
        {u"fileExt31"_s, primitive(Boolean), false},
        {u"fileExt32"_s, primitive(Boolean), false},
        {u"fileExt33"_s, primitive(Boolean), false},
        {u"fileExt34"_s, primitive(Boolean), false},
        {u"fileExt35"_s, primitive(Boolean), false},
        {u"fileExt36"_s, primitive(Boolean), true},
        {u"fileExt37"_s, primitive(Boolean), false},
        {u"engineID"_s, primitive(Int32), qint64(4)},
        {u"autoCrystal"_s, primitive(Boolean), true},
        {u"secondaryEngineID"_s, primitive(Int32), qint64(3)},
        {u"formatID"_s, primitive(Int32), qint64(1)},
        {u"animationFormatID"_s, primitive(Int32), qint64(5)},
        {u"animationMultiThreading"_s, primitive(Boolean), false},
        {u"animationQuality"_s, primitive(Int32), qint64(1)},
        {u"webmWithAudio"_s, primitive(Boolean), false},
        {u"singleFrameAnimation"_s, primitive(Boolean), false},
        {u"gifParams"_s, primitive(Int32), qint64(0)},
        {u"separateTiles"_s, primitive(Boolean), false},
        {u"applyEffects"_s, primitive(Boolean), false},
        {u"applyWatermark"_s, primitive(Boolean), false},
        {u"keepOriginalSize"_s, primitive(Boolean), true},
        {u"combineInOne"_s, primitive(Boolean), false},
        {u"combineParam"_s, primitive(Int32), qint64(0)},
        {u"horizontally"_s, primitive(Boolean), false},
        {u"substBlackFrames"_s, primitive(Boolean), true},
        {u"outputToYourFolder"_s, primitive(Boolean), false},
        {u"outputPath"_s, text(), u""_s},
        {u"preserveFS"_s, primitive(Boolean), false},
        {u"addTime"_s, primitive(Boolean), false},
        {u"animategGif"_s, primitive(Boolean), false},
        {u"delay"_s, primitive(Int32), qint64(2)},
        {u"vtxExt"_s, primitive(Boolean), true},
        {u"removeVideoExt"_s, primitive(Boolean), false},
        {u"classicOutput"_s, primitive(Boolean), true},
        {u"fixedMatrix"_s, primitive(Boolean), false},
        {u"vtmXML"_s, primitive(Boolean), false},
        {u"vtmCombinedXML"_s, primitive(Boolean), false},
        {u"vtmTXT"_s, primitive(Boolean), false},
        {u"vtmCombinedTXT"_s, primitive(Boolean), false},
        {u"vtmVTT"_s, primitive(Boolean), false},
        {u"vtmVTTString"_s, text(), u"/assets/"_s},
        {u"jpegQuality"_s, primitive(Int32), qint64(90)},
        {u"langID"_s, primitive(Int32), qint64(1)},
        {u"economyMode"_s, primitive(Boolean), true},
        {u"skipExisting"_s, primitive(Boolean), false},
        {u"itsOwnFolder"_s, primitive(Boolean), false},
        {u"restorePosition"_s, primitive(Boolean), false},
        {u"restorePositionX"_s, primitive(Int32), qint64(0)},
        {u"restorePositionY"_s, primitive(Int32), qint64(0)},
        {u"addRecursively_rule_for_FolderBrowser_Only"_s, primitive(Boolean), true},
        {u"txtStart"_s, text(), u""_s},
        {u"txtFinish"_s, text(), u""_s},
        {u"incrementalFilenames"_s, primitive(Boolean), false},
        {u"addSuffix"_s, primitive(Boolean), false},
        {u"suffix"_s, text(), u""_s},
        {u"timeIsLimited"_s, primitive(Boolean), true},
        {u"timeLimit"_s, primitive(Int32), qint64(6)},
        {u"animationTimeIsLimited"_s, primitive(Boolean), true},
        {u"animationTimeLimit"_s, primitive(Int32), qint64(7)},
        {u"scrollableMainWindow"_s, primitive(Boolean), false},
        {u"deleteBrokenVTXInTheOutputFolder"_s, primitive(Boolean), false},
        {u"showRemotePathsForNetworkDrives"_s, primitive(Boolean), true},
        {u"theSameDateTime"_s, primitive(Boolean), false},
        {u"doubleSizedTiles"_s, primitive(Boolean), true},
        {u"displayConfirmation"_s, primitive(Boolean), true},
        {u"scheme"_s, primitive(Int32), qint64(0)},
        {u"customFilename"_s, text(), u""_s},
        {u"preventCollisions"_s, primitive(Int32), qint64(0)},
        {u"useModernFolderBrowser"_s, primitive(Boolean), true},
    };
    return fields;
}

Value blockColour(const QString &text)
{
    QString digits = text.trimmed();
    while (digits.startsWith(u'#'))
        digits.remove(0, 1);
    bool read = false;
    const quint32 number = digits.toUInt(&read, 16);
    if (!read)
        return colour(0xFF000000U);
    return colour(digits.size() <= 6 ? 0xFF000000U | number : number);
}

Value blockFont(const QString &name, double size, bool bold)
{
    return object(u"System.Drawing.Font"_s, drawing(),
                  {{u"Name"_s, text(), name.isEmpty() ? u"Arial"_s : name}, {u"Size"_s, primitive(Single), size > 0 ? size : 9.0},
                   {u"Style"_s, ownClass(u"System.Drawing.FontStyle"_s, drawing()), number(u"System.Drawing.FontStyle"_s, bold ? 1 : 0)},
                   {u"Unit"_s, ownClass(u"System.Drawing.GraphicsUnit"_s, drawing()), number(u"System.Drawing.GraphicsUnit"_s, PointUnit)}});
}

QByteArray makeBlock(const QString &video, const std::vector<FrameMark> &frames, const BlockValues &profile, const BlockValues &program)
{
    std::vector<Value> places;
    for (const FrameMark &frame : frames) {
        places.push_back(object(beans() + u"PictureSizeVTM"_s, library(),
                                {{u"<rect>k__BackingField"_s, ownClass(u"System.Drawing.Rectangle"_s, drawing()), rectangle(frame)},
                                 {u"<marked>k__BackingField"_s, primitive(Int32), qint64(0)},
                                 {u"<pathToVideo>k__BackingField"_s, text(), video},
                                 {u"time"_s, primitive(Double), frame.seconds},
                                 {u"<reserved>k__BackingField"_s, primitive(Int64), qint64(0)},
                                 {u"<reserved2>k__BackingField"_s, primitive(Int64), qint64(0)},
                                 {u"cts"_s, ownClass(beans() + u"ChosenTimes_Shorten"_s, library()), {}}}));
    }
    BlockValues settings = profile;
    settings.insert(u"hardcoded_times"_s, noTimes());
    const ThingPtr root = object(
        beans() + u"VTXBean"_s, library(),
        {{u"<collection>k__BackingField"_s, systemClass(u"System.Collections.ArrayList"_s), arrayList({video})},
         {u"<reserved>k__BackingField"_s, primitive(Int64), qint64(0)},
         {u"picturesSizes"_s, systemClass(u"System.Collections.ArrayList"_s), arrayList(std::move(places))},
         {u"options"_s, ownClass(beans() + u"SettingsBean"_s, library()), bean(u"SettingsBean"_s, profileFields(), settings)},
         {u"settings"_s, ownClass(beans() + u"EnvironmentBean"_s, library()), bean(u"EnvironmentBean"_s, programFields(), program)},
         {u"sideAnimationFile"_s, primitive(Boolean), false}});
    const QByteArray stream = writeStream(root, library());
    QByteArray body(4, '\0');
    qToLittleEndian(qint32(stream.size()), body.data());
    body += gzipped(stream);
    return Begin.toByteArray() + body + Length.toByteArray() + QByteArray::number(body.size()) + Finish.toByteArray();
}

std::optional<SheetData> readBlock(const QByteArray &picture)
{
    if (!picture.endsWith(Finish))
        return {};
    const qsizetype digitsEnd = picture.size() - Finish.size();
    const qsizetype length = picture.lastIndexOf(Length);
    const qsizetype digitsStart = length + Length.size();
    if (length < 0 || digitsStart >= digitsEnd || digitsEnd - length > DigitsRoom)
        return {};
    bool read = false;
    const qsizetype size = picture.mid(digitsStart, digitsEnd - digitsStart).toLongLong(&read);
    // A block holds at least the four bytes of its length and something packed
    if (!read || size < 5 || size > length - Begin.size() || QByteArrayView(picture).mid(length - size - Begin.size(), Begin.size()) != Begin)
        return {};
    const QByteArray body = picture.mid(length - size, size);
    const qint32 told = qFromLittleEndian<qint32>(body.constData());
    if (told <= 0 || told > Largest)
        return {};
    const QByteArray stream = unpacked(body.mid(4), told);
    if (stream.size() != told)
        return {};  // it says one length and holds another: damaged
    const ReadStream objects(stream);
    if (!objects.root() || !objects.root()->name.endsWith("VTXBean"_L1))
        return {};
    return sheetData(*objects.root());
}

}  // namespace thumbnails
