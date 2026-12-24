// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "config/applies.h"
#include "config/choices.h"
#include "config/profile.h"
#include "core/combine.h"
#include "core/header_text.h"
#include "core/sheet_block.h"
#include "core/sheet_name.h"
#include "core/sheet_shape.h"
#include "core/simple_grid.h"
#include "core/special_grid.h"
#include "core/gzip.h"
#include "core/texts.h"
#include "core/timeline.h"
#include "core/video_names.h"
#include "engine/block_values.h"

#include <QCryptographicHash>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QTest>

// --- Version ------------------------------------------------------------
// test_python_values.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// What the Python version 3.1.161 calculated is what this version calculates: the same video and profile give the same sheet.
using namespace Qt::StringLiterals;
using namespace thumbnails;

namespace {

SheetRules rulesOf(const QJsonValue &v)
{
    return {v[0].toInteger(), v[1].toInteger(), v[2].toInteger(), v[3].toInteger(), v[4].toInteger(), v[5].toInteger(),
            v[6].toDouble(), v[7].toInteger(), v[8].toInteger(), v[9].toDouble()};
}

template <typename Make>
QJsonValue tried(const Make &make)
{
    try {
        const Grid grid = make();
        return QJsonArray{grid.columns, grid.rows, grid.thumbnailWidth, grid.thumbnailHeight};
    } catch (const GridError &) {
        return QJsonValue::Null;
    }
}

Cut cutOf(const QJsonValue &v)
{
    return {v[0].toDouble(), v[1].toBool() ? CutUnit::Percent : CutUnit::Seconds};
}

std::optional<Part> partOf(const QJsonValue &v)
{
    if (v.isNull())
        return {};
    return Part{cutOf(v), Density(v[2].toInt()), v[3].toDouble(), v[4].toDouble(), v[5].toDouble()};
}

// The answer, or {"error": message} for a refused value, as the Python version wrote it
template <typename Make>
QJsonValue answered(const Make &make)
{
    try {
        return make();
    } catch (const PersonError &error) {
        return QJsonObject{{"error", error.message()}};
    }
}

QJsonObject plainValues(const BlockValues &values)
{
    QJsonObject plain;
    for (auto at = values.begin(); at != values.end(); ++at) {
        plain.insert(at.key(), std::visit([](const auto &value) -> QJsonValue {
            using Type = std::decay_t<decltype(value)>;
            if constexpr (std::is_same_v<Type, std::monostate> || std::is_same_v<Type, objects::ThingPtr>)
                return QJsonValue::Null;
            else
                return QJsonValue(value);
        }, at.value()));
    }
    return plain;
}

}  // namespace

class TestPythonValues : public QObject {
    Q_OBJECT

private slots:
    void initTestCase()
    {
        QFile file(u":/data/python_values.json"_s);
        QVERIFY(file.open(QIODevice::ReadOnly));
        m_values = QJsonDocument::fromJson(file.readAll()).object();
        QVERIFY(m_values.size() > 5);
    }

    void theAutomaticGrid()
    {
        for (const QJsonValue &v : list("automatic")) {
            const std::optional<qint64> least = v[4].isNull() ? std::nullopt : std::optional(v[4].toInteger());
            const double aspect = v[1].toDouble() / v[2].toDouble();
            QCOMPARE(tried([&] { return automaticGrid(v[3].toDouble(), aspect, rulesOf(v[0]), least); }), v[5]);
        }
    }

    void theFixedGrid()
    {
        for (const QJsonValue &v : list("simple")) {
            const SimpleGridRules simple{v[3].toInteger(), v[4].toInteger(), v[5].toInteger(), TileHeight(v[6].toInt()), v[7].toInteger(),
                                         v[8].toBool(), v[9].toBool(), v[10].toBool()};
            QCOMPARE(tried([&] { return simpleGrid(v[1].toInteger(), v[2].toInteger(), simple, rulesOf(v[0])); }), v[11]);
        }
    }

    void theMosaicGridAndItsPlaces()
    {
        for (const QJsonValue &v : list("special")) {
            const SpecialLayout &layout = presets().at(size_t(v[0].toInt()));
            QCOMPARE(tried([&] { return specialGrid(v[2].toInteger(), v[3].toInteger(), layout, rulesOf(v[1])); }), v[4]);
            QCOMPARE(layoutPicture(layout), v[5].toString());
            QCOMPARE(parseLayout(v[5].toString()), layout);
            const SheetRules sheet{1920, 1080, 5, 60, 3, 4};
            QJsonArray places;
            for (const Place &place : tilePlaces(specialGrid(1920, 1080, layout, sheet), &layout, 3, 4))
                places.append(QJsonArray{place.left, place.top, place.width, place.height});
            QCOMPARE(QJsonValue(places), v[6]);
        }
    }

    void theMomentsOfTheFrames()
    {
        for (const QJsonValue &v : list("timeline")) {
            TimelineRules rules;
            rules.cutStart = cutOf(v[3]);
            rules.cutEnd = cutOf(v[4]);
            rules.firstAtStart = v[5].toBool();
            rules.lastAtEnd = v[6].toBool();
            if (!v[7].isNull())
                rules.stepSeconds = v[7].toDouble();
            rules.intro = partOf(v[8]);
            rules.outro = partOf(v[9]);
            rules.specialMatrix = v[10].toBool();
            rules.extend = v[11].toBool();
            const std::vector<double> positions = timelinePositions(v[0].toDouble(), v[1].toDouble(), v[2].toInteger(), rules);
            const QJsonArray wanted = v[12].toArray();
            QCOMPARE(qsizetype(positions.size()), wanted.size());
            for (qsizetype at = 0; at < wanted.size(); ++at)
                QVERIFY(std::abs(positions[size_t(at)] - wanted[at].toDouble()) < 1e-9);
            if (!v[13].isNull())
                QCOMPARE(placesNeeded(v[0].toDouble(), v[1].toDouble(), rules), v[13].toInteger());
        }
    }

    void theShuffledOrder()
    {
        for (const QJsonValue &v : list("shuffled")) {
            QJsonArray order;
            for (const int number : placeOrder(tilePlaces({v[0].toInteger(), v[1].toInteger(), 10, 10}, nullptr, 0, 0), Flow::Shuffle, v[2].toString()))
                order.append(number);
            QCOMPARE(QJsonValue(order), v[3]);
        }
    }

    void theDetailsOfAVideo()
    {
        for (const QJsonValue &v : list("headers")) {
            const VideoInfo info = parseProbeJson(v[0].toString().toUtf8());
            const auto values = variableValues(Video::file(u"/no/such/film.mkv"_s), info, v[1].toBool(), QDate(2026, 12, 24));
            for (const Variable &variable : headerVariables()) {
                const QString name = QString::fromLatin1(variable.name);
#ifdef Q_OS_WIN
                if (name == "%path%"_L1 || name == "%folder%"_L1)
                    continue;  // the values come from Linux
#endif
                QCOMPARE(values.value(name), v[2][name].toString());
            }
            QCOMPARE(info.rotationClockwise, v[3].toInt());
            QCOMPARE(info.oddRotationClockwise.value_or(-1), v[4].toDouble(-1));
            QCOMPARE(info.displaySize(), std::pair(v[5].toInt(), v[6].toInt()));
            QCOMPARE(info.frameSeconds(), v[7].toDouble());
        }
    }

    void theNamesOfWebAddresses()
    {
        for (const QJsonValue &v : list("addresses")) {
            const std::optional<Video> video = webAddress(v[0].toString());
            QVERIFY(video);
            QCOMPARE(video->safeName(), v[1].toString());
            QCOMPARE(video->name(), v[2].toString());
            QCOMPARE(video->folder(), v[3].toString());
            QCOMPARE(video->tag(), v[4].toString());
        }
    }

    void theLanguageOfTheComputer()
    {
        for (const QJsonValue &v : list("languages"))
            QCOMPARE(matchingLanguage(v[0].toVariant().toStringList()), v[1].toString());
    }

    void everyFieldOfTheProfileAndTheProgram()
    {
        const QStringList kinds{u"bool"_s, u"int"_s, u"float"_s, u"text"_s, u"choice"_s, u"colour"_s, u"font"_s, u"path"_s};
        const QJsonArray wanted = list("fields");
        QCOMPARE(qsizetype(allFields().size()), wanted.size());
        for (qsizetype at = 0; at < wanted.size(); ++at) {
            const Field &field = allFields()[size_t(at)];
            QJsonArray choices;
            for (const Choice &choice : field.choices)
                choices.append(QJsonArray{QString::fromUtf8(choice.value), QString::fromUtf8(choice.shown)});
            QJsonArray parts;
            for (const char *part : field.parts)
                parts.append(QString::fromLatin1(part));
            const QJsonArray held{field.keyText(), QString::fromUtf8(field.page), QString::fromUtf8(field.group), QString::fromUtf8(field.label),
                                  kinds[int(field.kind)], std::visit([](const auto &value) { return QJsonValue(value); }, field.standard), choices,
                                  QString::fromUtf8(field.hover), field.name(), QString::fromUtf8(field.after), field.program, field.shown, parts};
            QCOMPARE(QJsonValue(held), wanted[at]);
        }
    }

    void theSettingsThatDoNothing()
    {
        for (const QJsonValue &v : list("idle")) {
            const CurrentValue current = [&v](const char *key) -> FieldValue {
                const QJsonValue value = v[0][QLatin1StringView(key)];
                return value.isBool() ? FieldValue(value.toBool()) : FieldValue(value.toString());
            };
            QJsonObject idle;
            QJsonArray options;
            for (const Field &field : allFields()) {
                if (const auto reason = idleReason(field.keyText(), current))
                    idle.insert(field.keyText(), QString::fromUtf8(*reason));
            }
            QCOMPARE(QJsonValue(idle), v[1]);
            for (const auto &[key, option] : {std::pair("intro_density", "oftener"), {"intro_density", "each"}, {"outro_density", "oftener"},
                                              {"outro_density", "each"}, {"name_taken", "number_always"}}) {
                if (const auto reason = idleOptionReason(QString::fromLatin1(key), QString::fromLatin1(option), current))
                    options.append(QJsonArray{QString::fromLatin1(key), QString::fromLatin1(option), QString::fromUtf8(*reason)});
            }
            QCOMPARE(QJsonValue(options), v[2]);
        }
    }

    // The block behind a sheet is the same to the byte, once unpacked (D-028)
    void theBlockBehindASheet()
    {
        for (const QJsonValue &v : list("blocks")) {
            BlockValues profile;
            BlockValues program;
            if (v[0].toBool()) {
                profile[u"xTiles"_s] = qint64(7);
                profile[u"bgColor"_s] = blockColour(u"#102030"_s);
                profile[u"timeColor"_s] = blockColour(u"bad"_s);
                profile[u"timeFont"_s] = blockFont(u"Noto Sans"_s, 14, true);
                profile[u"specificTimestep"_s] = 1e308;
                profile[u"cutFirst"_s] = false;
                profile[u"customBGPath"_s] = u"/é.png"_s;
                program[u"jpegQuality"_s] = qint64(92);
                program[u"suffix"_s] = u"_x"_s;
            }
            std::vector<FrameMark> frames;
            for (int at = 0; at < v[1].toInt(); ++at)
                frames.push_back({6 + 364 * at, 118, 359, 201, 1.0 + at * 2.5});
            const QByteArray block = makeBlock(u"/videos/é clip.mp4"_s, frames, profile, program);
            const QByteArray stream = unpacked(block.mid(8 + 4), 1024 * 1024);
            QCOMPARE(stream.size(), v[2].toInteger());
            QCOMPARE(QString::fromLatin1(QCryptographicHash::hash(stream, QCryptographicHash::Sha256).toHex()), v[3].toString());
            QCOMPARE(readBlock("a picture" + block)->frames, frames);
        }
    }

    void theNamesOfSheetsAndFrames()
    {
        for (const QJsonValue &v : list("names")) {
            NamingRules rules;
            rules.naming = Naming(v[1].toInt());
            rules.removeExtension = v[2].toBool();
            rules.suffix = v[3].toString();
            const auto names = [&]() -> QJsonValue {
                const QString base = sheetBase(v[0].toString(), rules, v[4].toString());
                return QJsonArray{base, sheetFileName(base, {}, rules), sheetFileName(base + partText(2), 7, rules), schemeNumbered(base, 12),
                                  frameBase(base, 3), frameBase(base, 3, 3725.6), QJsonArray::fromStringList(jobFolderNames(base))};
            };
            QCOMPARE(answered(names), v[5]);
        }
        for (const QJsonValue &v : list("problems"))
            QCOMPARE(nameProblem(v[0].toString(), v[1].toBool()), v[2].toString());
    }

    void combiningSheets()
    {
        for (const QJsonValue &v : list("pack_sizes")) {
            QCOMPARE(answered([&]() -> QJsonValue {
                const auto size = packSize(v[0].toString());
                return size ? QJsonValue(*size) : QJsonValue::Null;
            }), v[1]);
        }
        for (const QJsonValue &v : list("packs")) {
            QJsonArray sizes;
            for (const qint64 size : packs(v[0].toInteger(), v[1].isNull() ? std::nullopt : std::optional(v[1].toInteger())))
                sizes.append(size);
            QCOMPARE(QJsonValue(sizes), v[2]);
        }
        for (const QJsonValue &v : list("packing")) {
            std::vector<QSize> sizes;
            for (const QJsonValue &size : v[0].toArray())
                sizes.emplace_back(size[0].toInt(), size[1].toInt());
            const Packing packing = pack(sizes, v[1].toBool());
            QJsonArray places;
            for (const auto &[left, top] : packing.places)
                places.append(QJsonArray{left, top});
            QCOMPARE(QJsonValue(QJsonArray{packing.width, packing.height, places}), v[2]);
        }
    }

    void theShapeOfATile()
    {
        const QStringList names{u"TOP_LEFT"_s, u"TOP_RIGHT"_s, u"BOTTOM_RIGHT"_s, u"BOTTOM_LEFT"_s, u"TOP_LEFT_BOTTOM_RIGHT"_s, u"TOP_RIGHT_BOTTOM_LEFT"_s};
        for (const QJsonValue &v : list("corners")) {
            const qsizetype which = names.indexOf(v[0].toString());
            QVERIFY2(which >= 0, qPrintable(v[0].toString()));
            const QPolygonF corners = tileCorners(3, 4, 100, 57, Corners(which));
            QCOMPARE(corners.size(), v[1].toArray().size());
            for (qsizetype at = 0; at < corners.size(); ++at) {
                QCOMPARE(corners[at].x(), v[1][at][0].toDouble());
                QCOMPARE(corners[at].y(), v[1][at][1].toDouble());
            }
        }
    }

    void theVideoExtensionsAndTheClock()
    {
        for (const QJsonValue &v : list("extensions")) {
            const QSet<QString> chosen = chosenExtensions(v[0].toString());
            QStringList sorted(chosen.begin(), chosen.end());
            sorted.sort();
            QCOMPARE(QJsonValue(QJsonArray::fromStringList(sorted)), v[1]);
            QCOMPARE(extensionsText(chosen), v[2].toString());
        }
        for (const QJsonValue &v : list("extension_of"))
            QCOMPARE(extensionOf(v[0].toString()), v[1].toString());
        for (const QJsonValue &v : list("clocks"))
            QCOMPARE(clockText(v[0].toDouble()), v[1].toString());
    }

    void theMessagesForValuesThatCannotBeUsed()
    {
        for (const QJsonValue &v : list("layouts"))
            QCOMPARE(answered([&] { return QJsonValue(layoutPicture(parseLayout(v[0].toString()))); }), v[1]);
        for (const QJsonValue &v : list("bad_sheets")) {
            QCOMPARE(answered([&]() -> QJsonValue {
                const Grid grid = automaticGrid(600, 1.5, rulesOf(v[0]));
                return QJsonArray{grid.columns, grid.rows};
            }), v[1]);
        }
        for (const QJsonValue &v : list("bad_timelines")) {
            TimelineRules rules;
            rules.cutStart = cutOf(v[0]);
            rules.cutEnd = cutOf(v[1]);
            rules.firstAtStart = v[2].toBool();
            rules.lastAtEnd = v[3].toBool();
            if (!v[4].isNull())
                rules.stepSeconds = v[4].toDouble();
            rules.intro = partOf(v[5]);
            rules.outro = partOf(v[6]);
            rules.specialMatrix = v[7].toBool();
            rules.extend = v[8].toBool();
            QCOMPARE(answered([&] { return QJsonValue(qint64(timelinePositions(600, .04, 9, rules).size())); }), v[9]);
        }
        for (const QJsonValue &v : list("bad_probes"))
            QCOMPARE(answered([&] { return QJsonValue(parseProbeJson(v[0].toString().toUtf8()).durationSeconds); }), v[1]);
    }

    void theChoicesOfOlderProfilesAndSettings()
    {
        for (const QJsonValue &v : list("old_profiles"))
            QCOMPARE(QJsonValue(profileChoices(v[0].toObject(), v[1].toBool())), v[2]);
        for (const QJsonValue &v : list("old_programs"))
            QCOMPARE(QJsonValue(programChoices(v[0].toObject())), v[1]);
    }

    void theProfileInsideTheBlock()
    {
        for (const QJsonValue &v : list("block_values")) {
            Profile profile(u"x"_s);
            FieldValues program(FieldValues::Of::Program);
            const QJsonObject forProfile = v[0].toObject();
            const QJsonObject forProgram = v[1].toObject();
            for (auto at = forProfile.begin(); at != forProfile.end(); ++at)
                profile.set(at.key(), at.value());
            for (auto at = forProgram.begin(); at != forProgram.end(); ++at)
                program.set(at.key(), at.value());
            QCOMPARE(QJsonValue(plainValues(profileBlockValues(profile))), v[2]);
            QCOMPARE(QJsonValue(plainValues(programBlockValues(program))), v[3]);
        }
    }

private:
    QJsonArray list(const char *name) const
    {
        const QJsonArray found = m_values[QLatin1StringView(name)].toArray();
        if (found.isEmpty())
            qFatal("the values of %s are missing", name);
        return found;
    }

    QJsonObject m_values;
};

QTEST_GUILESS_MAIN(TestPythonValues)
#include "test_python_values.moc"
