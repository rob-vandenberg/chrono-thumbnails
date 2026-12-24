// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/object_stream.h"
#include "core/object_stream_records.h"

#include <QHash>
#include <QStringDecoder>
#include <QtEndian>

#include <bit>
#include <stdexcept>

// --- Version ------------------------------------------------------------
// object_stream_reader.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails::objects {

namespace {

// A damaged or hostile stream never makes the program take more room or time than any sheet needs
constexpr qint64 MostPlaces = 1'000'000;
constexpr qint64 MostThings = 1'000'000;
constexpr int MostRanks = 32;
constexpr int DeepestObject = 200;

class Damaged : public std::runtime_error {
public:
    Damaged() : std::runtime_error("the block of a sheet is damaged") {}
};

struct ClassTold {
    QString name;
    QStringList members;
    std::vector<Kind> kinds;
};

class Reader {
public:
    Reader(const QByteArray &data, std::vector<ThingPtr> &things) : m_data(data), m_things(things) {}

    ThingPtr root()
    {
        for (int kind = byte(); kind != End; kind = byte())
            record(kind);
        for (const ThingPtr &thing : m_things) {
            for (Member &member : thing->members)
                settle(member.value);
            for (Value &item : thing->items)
                settle(item);
        }
        const ThingPtr *found = std::get_if<ThingPtr>(&m_objects[m_root]);
        return found && *found && (*found)->form == Thing::Form::Object ? *found : nullptr;
    }

private:
    // Puts an object in the place of its mention, now that the whole stream is read
    void settle(Value &value)
    {
        const ThingPtr *thing = std::get_if<ThingPtr>(&value);
        if (thing && *thing && (*thing)->form == Thing::Form::Mention)
            value = Value(m_objects.value((*thing)->number));
    }

    void count(qint64 things)
    {
        m_count += things;
        if (m_count > MostThings)
            throw Damaged();
    }

    const char *take(qsizetype size)
    {
        if (size < 0 || size > m_data.size() - m_at)
            throw Damaged();
        const char *from = m_data.constData() + m_at;
        m_at += size;
        return from;
    }

    int byte() { return quint8(*take(1)); }

    template <typename Number>
    Number fixed() { return qFromLittleEndian<Number>(take(sizeof(Number))); }

    qint32 whole() { return fixed<qint32>(); }

    QString line()
    {
        qint64 size = 0;
        bool ended = false;
        for (int part = 0; part < 5 && !ended; ++part) {  // the length takes five bytes at most
            const int value = byte();
            size |= qint64(value & 0x7F) << (7 * part);
            ended = !(value & 0x80);
        }
        if (!ended)
            throw Damaged();
        const char *from = take(size);
        QStringDecoder decoder(QStringDecoder::Utf8, QStringDecoder::Flag::Stateless);
        const QString text = decoder(QByteArrayView(from, size));
        if (decoder.hasError())
            throw Damaged();
        return text;
    }

    Value plain(int kind)
    {
        switch (kind) {
        case Boolean: return byte() != 0;
        case Byte: return qint64(byte());
        case Int16: return qint64(fixed<qint16>());
        case Int32: return qint64(whole());
        case Int64: return fixed<qint64>();
        case Double: return std::bit_cast<double>(fixed<quint64>());
        case Single: return double(std::bit_cast<float>(fixed<quint32>()));
        case String: return line();
        default: throw Damaged();
        }
    }

    std::vector<Kind> kinds(qsizetype amount)
    {
        std::vector<Kind> found(static_cast<size_t>(amount));
        for (Kind &kind : found)
            kind.code = KindCode(byte());
        for (Kind &kind : found) {
            if (kind.code == KindCode::Primitive || kind.code == KindCode::PrimitiveArray)
                kind.primitive = byte();
            if (kind.code == KindCode::SystemClass || kind.code == KindCode::OwnClass)
                kind.name = line();
            if (kind.code == KindCode::OwnClass)
                whole();
        }
        return found;
    }

    ThingPtr made(Thing::Form form)
    {
        auto thing = std::make_shared<Thing>();
        thing->form = form;
        m_things.push_back(thing);
        return thing;
    }

    ThingPtr marker(Thing::Form form, qint32 number)
    {
        auto thing = std::make_shared<Thing>();
        thing->form = form;
        thing->number = number;
        return thing;
    }

    Value any()
    {
        for (;;) {
            const int kind = byte();
            switch (kind) {
            case Reference: return marker(Thing::Form::Mention, whole());  // it may still be further on
            case Null: return {};
            case NullMultiple256: return marker(Thing::Form::EmptyPlaces, byte());
            case NullMultiple: return marker(Thing::Form::EmptyPlaces, whole());
            case MemberPrimitive: return plain(byte());
            case Library: record(kind); break;  // told right where the object that needs it stands
            default: return record(kind);
            }
        }
    }

    Value record(int kind)
    {
        struct Depth {
            explicit Depth(int &depth) : m_depth(depth)
            {
                if (++m_depth > DeepestObject)
                    throw Damaged();
            }
            ~Depth() { --m_depth; }
            int &m_depth;
        } depth(m_depth);
        switch (kind) {
        case Header:
            m_root = whole();
            take(12);
            return {};
        case Library:
            whole();
            line();
            return {};
        case SystemClassRecord:
        case ClassRecord: return newClass(kind);
        case ClassWithId: {
            const qint32 number = whole();
            const auto told = m_classes.constFind(whole());
            if (told == m_classes.constEnd())
                throw Damaged();
            return object(number, ClassTold(*told));
        }
        case ObjectString: {
            const qint32 number = whole();
            count(1);
            const QString text = line();
            m_objects[number] = text;
            return text;
        }
        case ArrayObject:
        case ArrayString: {
            const qint32 number = whole();
            const qint32 size = whole();
            count(1);
            const ThingPtr row = made(Thing::Form::Row);
            places(*row, size);
            return known(number, row);
        }
        case ArrayPrimitive: {
            const qint32 number = whole();
            const qint32 size = whole();
            if (size < 0 || size > MostPlaces)
                throw Damaged();
            count(qint64(size) + 1);
            const ThingPtr row = made(Thing::Form::NumberRow);
            row->primitive = byte();
            for (qint32 item = 0; item < size; ++item)
                row->items.push_back(plain(row->primitive));
            return known(number, row);
        }
        case BinaryArray: return rows();
        default: throw Damaged();
        }
    }

    Value known(qint32 number, const ThingPtr &thing)
    {
        m_objects[number] = thing;
        return thing;
    }

    Value newClass(int kind)
    {
        const qint32 number = whole();
        ClassTold told;
        told.name = line();
        const qint32 size = whole();
        if (size < 0 || size > MostPlaces)
            throw Damaged();
        count(qint64(size) + 1);
        for (qint32 member = 0; member < size; ++member)
            told.members.append(line());
        told.kinds = kinds(size);
        if (kind == ClassRecord)
            whole();
        m_classes[number] = told;
        return object(number, told);
    }

    Value object(qint32 number, const ClassTold &told)
    {
        count(1 + told.members.size());
        const ThingPtr thing = made(Thing::Form::Object);
        thing->name = told.name;
        m_objects[number] = thing;
        for (qsizetype member = 0; member < told.members.size(); ++member) {
            const Kind &kind = told.kinds[size_t(member)];
            thing->members.push_back({told.members[member], {}, kind.code == KindCode::Primitive ? plain(kind.primitive) : any()});
        }
        return thing;
    }

    Value rows()
    {
        const qint32 number = whole();
        const int shape = byte();
        const qint32 ranks = whole();
        if (ranks < 1 || ranks > MostRanks)
            throw Damaged();
        qint64 total = 1;
        for (qint32 rank = 0; rank < ranks; ++rank) {
            const qint32 size = whole();
            if (size < 0)
                throw Damaged();
            total *= size;
            if (total > MostPlaces)
                throw Damaged();
        }
        if (shape >= 3 && shape <= 5)  // the shapes that also tell where each rank starts
            take(4 * qsizetype(ranks));
        const Kind kind = kinds(1).front();
        count(1);
        const ThingPtr row = made(Thing::Form::Row);
        if (kind.code == KindCode::Primitive) {
            count(total);
            for (qint64 item = 0; item < total; ++item)
                row->items.push_back(plain(kind.primitive));
        } else {
            places(*row, total);
        }
        return known(number, row);
    }

    // A run of empty places is written once and counts for several, never for more than the row's own room
    void places(Thing &row, qint64 size)
    {
        if (size < 0 || size > MostPlaces)
            throw Damaged();
        count(size);
        while (qint64(row.items.size()) < size) {
            Value item = any();
            const ThingPtr *thing = std::get_if<ThingPtr>(&item);
            if (thing && *thing && (*thing)->form == Thing::Form::EmptyPlaces) {
                if ((*thing)->number < 0)
                    throw Damaged();
                row.items.resize(size_t(std::min(size, qint64(row.items.size()) + (*thing)->number)));
            } else {
                row.items.push_back(std::move(item));
            }
        }
    }

    const QByteArray &m_data;
    std::vector<ThingPtr> &m_things;
    QHash<qint32, Value> m_objects;
    QHash<qint32, ClassTold> m_classes;
    qsizetype m_at = 0;
    qint64 m_count = 0;
    qint32 m_root = 0;
    int m_depth = 0;
};

}  // namespace

ReadStream::ReadStream(const QByteArray &data)
{
    try {
        m_root = Reader(data, m_things).root();
    } catch (const Damaged &) {
        m_root = nullptr;
    }
}

ReadStream::~ReadStream()
{
    m_root = nullptr;
    for (const ThingPtr &thing : m_things) {  // objects may mention each other in a circle
        thing->members.clear();
        thing->items.clear();
    }
}

}  // namespace thumbnails::objects
