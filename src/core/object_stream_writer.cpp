// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/object_stream.h"
#include "core/object_stream_records.h"

#include <QHash>
#include <QtEndian>

#include <algorithm>
#include <bit>
#include <cmath>
#include <deque>
#include <limits>
#include <stdexcept>
#include <unordered_map>

// --- Version ------------------------------------------------------------
// object_stream_writer.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails::objects {

namespace {

// Makes the bytes the way .NET's own writer makes them: the root first, and every object a member points at after it, in
// the order the members were met. A member that holds an object says only its number. Numbers, lines of text and value
// types stand where their member stands.
class Writer {
public:
    QByteArray stream(const ThingPtr &root, const QString &library)
    {
        byte(Header);
        for (const qint32 value : {1, -1, 1, 0})  // the root is object 1
            fixed(value);
        m_numbers[root.get()] = take();
        this->library(library);
        write(*root);
        while (!m_waiting.empty()) {
            const ThingPtr next = m_waiting.front();
            m_waiting.pop_front();
            write(*next);
        }
        byte(End);
        return m_out;
    }

private:
    void byte(int value) { m_out.append(char(value)); }

    template <typename Number>
    void fixed(Number value)
    {
        const Number little = qToLittleEndian(value);
        m_out.append(reinterpret_cast<const char *>(&little), sizeof little);
    }

    void line(const QString &value)
    {
        const QByteArray raw = value.toUtf8();
        qsizetype left = raw.size();
        do {  // the length, seven bits in a byte
            const int part = int(left & 0x7F);
            left >>= 7;
            byte(part | (left ? 0x80 : 0));
        } while (left);
        m_out.append(raw);
    }

    qint32 take() { return m_next++; }

    // The number of a collection of code, told once in the stream before it is used
    qint32 library(const QString &name)
    {
        const auto known = m_libraries.constFind(name);
        if (known != m_libraries.constEnd())
            return *known;
        const qint32 number = take();
        m_libraries.insert(name, number);
        byte(Library);
        fixed(number);
        line(name);
        return number;
    }

    static double real(const Value &value)
    {
        if (const double *number = std::get_if<double>(&value))
            return *number;
        return double(whole(value));
    }

    static qint64 whole(const Value &value)
    {
        if (const qint64 *number = std::get_if<qint64>(&value))
            return *number;
        if (const bool *yes = std::get_if<bool>(&value))
            return *yes ? 1 : 0;
        if (std::holds_alternative<std::monostate>(value))
            return 0;
        throw std::logic_error("a value of the wrong kind in the block of a sheet");
    }

    // A value too large for its room is written as the largest that fits: it never stops a sheet
    template <typename Number>
    void clamped(qint64 value)
    {
        fixed(Number(std::clamp<qint64>(value, std::numeric_limits<Number>::min(), std::numeric_limits<Number>::max())));
    }

    void plain(int kind, const Value &value)
    {
        switch (kind) {
        case Boolean: byte(whole(value) != 0); break;
        case Byte: byte(int(std::clamp<qint64>(whole(value), 0, 255))); break;
        case Int16: clamped<qint16>(whole(value)); break;
        case Int32: clamped<qint32>(whole(value)); break;
        case Int64: fixed(whole(value)); break;
        case Double: fixed(std::bit_cast<quint64>(real(value))); break;
        case Single: {
            const double number = real(value);
            constexpr double Largest = std::numeric_limits<float>::max();
            fixed(std::bit_cast<quint32>(float(std::isfinite(number) ? std::clamp(number, -Largest, Largest) : number)));
            break;
        }
        case String: line(std::get<QString>(value)); break;
        default: throw std::logic_error("a kind of value the block of a sheet does not have");
        }
    }

    void write(const Thing &thing)
    {
        const qint32 number = m_numbers.at(&thing);
        switch (thing.form) {
        case Thing::Form::Object: object(thing, number); break;
        case Thing::Form::Row:
            byte(ArrayObject);
            fixed(number);
            fixed(qint32(thing.items.size()));
            places(thing.items);
            break;
        case Thing::Form::ClassRow: {
            const qint32 code = library(thing.library);
            array(number, 0, thing.items.size());
            byte(int(KindCode::OwnClass));
            line(thing.name);
            fixed(code);
            places(thing.items);
            break;
        }
        case Thing::Form::NumberRow:
            byte(ArrayPrimitive);
            fixed(number);
            fixed(qint32(thing.items.size()));
            byte(thing.primitive);
            for (const Value &item : thing.items)
                plain(thing.primitive, item);
            break;
        case Thing::Form::RowOfRows:
            array(number, 1, thing.items.size());
            byte(int(KindCode::PrimitiveArray));
            byte(thing.primitive);
            places(thing.items);
            break;
        case Thing::Form::Mention:
        case Thing::Form::EmptyPlaces: throw std::logic_error("only a reader has these");
        }
    }

    void array(qint32 number, int shape, size_t size)
    {
        byte(BinaryArray);
        fixed(number);
        byte(shape);
        fixed(qint32(1));
        fixed(qint32(size));
    }

    void object(const Thing &thing, qint32 number)
    {
        // Every collection of code is told before the record that uses it, never in the middle of one
        if (!thing.library.isEmpty())
            library(thing.library);
        for (const Member &member : thing.members) {
            if (member.kind.code == KindCode::OwnClass)
                library(member.kind.library);
        }
        const auto told = m_classes.constFind(thing.name);
        if (told != m_classes.constEnd()) {
            byte(ClassWithId);
            fixed(number);
            fixed(*told);
        } else {
            m_classes.insert(thing.name, number);
            byte(thing.library.isEmpty() ? SystemClassRecord : ClassRecord);
            fixed(number);
            line(thing.name);
            fixed(qint32(thing.members.size()));
            for (const Member &member : thing.members)
                line(member.name);
            for (const Member &member : thing.members)
                byte(int(member.kind.code));
            for (const Member &member : thing.members)
                rest(member.kind);
            if (!thing.library.isEmpty())
                fixed(m_libraries.value(thing.library));
        }
        for (const Member &member : thing.members) {
            if (member.kind.code == KindCode::Primitive)
                plain(member.kind.primitive, member.value);
            else
                value(member.value);
        }
    }

    void rest(const Kind &kind)
    {
        if (kind.code == KindCode::Primitive || kind.code == KindCode::PrimitiveArray)
            byte(kind.primitive);
        if (kind.code == KindCode::SystemClass || kind.code == KindCode::OwnClass)
            line(kind.name);
        if (kind.code == KindCode::OwnClass)
            fixed(library(kind.library));
    }

    // Empty places in a row are counted, not written one by one
    void places(const std::vector<Value> &items)
    {
        qint32 empty = 0;
        const auto told = [&] {
            if (empty == 1) {
                byte(Null);
            } else if (empty > 1 && empty < 256) {
                byte(NullMultiple256);
                byte(empty);
            } else if (empty) {
                byte(NullMultiple);
                fixed(empty);
            }
            empty = 0;
        };
        for (const Value &item : items) {
            if (std::holds_alternative<std::monostate>(item)) {
                ++empty;
                continue;
            }
            told();
            value(item);
        }
        told();
    }

    void value(const Value &value)
    {
        if (const QString *words = std::get_if<QString>(&value)) {
            const auto known = m_texts.constFind(*words);
            if (known != m_texts.constEnd()) {
                byte(Reference);
                fixed(*known);
                return;
            }
            const qint32 number = take();
            m_texts.insert(*words, number);
            byte(ObjectString);
            fixed(number);
            line(*words);
            return;
        }
        const ThingPtr *thing = std::get_if<ThingPtr>(&value);
        if (!thing && !std::holds_alternative<std::monostate>(value))
            throw std::logic_error("a plain value where the block of a sheet has an object");
        if (!thing || !*thing) {
            byte(Null);
            return;
        }
        const auto known = m_numbers.find(thing->get());
        if ((*thing)->valueType) {  // it stands here itself, counted backwards
            const qint32 number = known == m_numbers.end() ? -take() : known->second;
            m_numbers[thing->get()] = number;
            object(**thing, number);
            return;
        }
        qint32 number = 0;
        if (known == m_numbers.end()) {
            number = take();
            m_numbers[thing->get()] = number;
            m_waiting.push_back(*thing);
        } else {
            number = known->second;
        }
        byte(Reference);
        fixed(number);
    }

    QByteArray m_out;
    qint32 m_next = 1;  // one counter for objects, collections of code and value types
    QHash<QString, qint32> m_classes;  // the name of a class: the object that told its members first
    QHash<QString, qint32> m_texts;    // a line of text is written once and mentioned after that
    QHash<QString, qint32> m_libraries;
    std::unordered_map<const Thing *, qint32> m_numbers;
    std::deque<ThingPtr> m_waiting;
};

}  // namespace

QByteArray writeStream(const ThingPtr &root, const QString &library)
{
    return Writer().stream(root, library);
}

}  // namespace thumbnails::objects
