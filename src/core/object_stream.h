// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include <QByteArray>
#include <QString>

#include <memory>
#include <optional>
#include <variant>
#include <vector>

// --- Version ------------------------------------------------------------
// object_stream.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// Writes and reads the stream of objects that the block behind a sheet holds (D-028): the binary format of .NET, only the
// records that block needs. Every object has a number; a second mention of it is a reference to that number.
namespace thumbnails::objects {

// The plain kinds of value, by the numbers the format gives them
enum Primitive { Boolean = 1, Byte = 2, Double = 6, Int16 = 7, Int32 = 8, Int64 = 9, Single = 11, String = 18 };

// How a class tells what a member holds, by the numbers the format gives them
enum class KindCode { Primitive = 0, Text = 1, AnyObject = 2, SystemClass = 3, OwnClass = 4, ObjectArray = 5, StringArray = 6, PrimitiveArray = 7 };

struct Kind {
    KindCode code = KindCode::AnyObject;
    int primitive = 0;
    QString name;     // of the class
    QString library;  // the collection of code the class lives in
};
Kind primitive(Primitive kind);
Kind text();
Kind anyObject();
Kind objectArray();
Kind systemClass(const QString &name);
Kind ownClass(const QString &name, const QString &library);

struct Thing;
using ThingPtr = std::shared_ptr<Thing>;
using Value = std::variant<std::monostate, bool, qint64, double, QString, ThingPtr>;

struct Member {
    QString name;
    Kind kind;
    Value value;
};

struct Thing {
    enum class Form {
        Object,
        Row,         // of objects
        ClassRow,    // of objects of one class
        NumberRow,   // of plain values
        RowOfRows,   // of rows of plain values
        Mention,     // while reading: an object told elsewhere in the stream
        EmptyPlaces  // while reading: a run of empty places
    };
    Form form = Form::Object;
    QString name;     // of the class
    QString library;  // empty for a class of .NET itself
    bool valueType = false;  // stands where its member stands, numbered backwards
    std::vector<Member> members;
    std::vector<Value> items;
    int primitive = Int32;  // of a row of plain values
    int number = 0;         // while reading

    const Value *member(QStringView memberName) const;
    ThingPtr thing(QStringView memberName) const;
    std::optional<qint64> whole(QStringView memberName) const;
    double real(QStringView memberName) const;
    QString line(QStringView memberName) const;
};

ThingPtr object(const QString &name, const QString &library, std::vector<Member> members, bool valueType = false);
ThingPtr row(std::vector<Value> items);

QByteArray writeStream(const ThingPtr &root, const QString &library);

// A stream read back. It keeps every object, since objects may mention each other in a circle.
class ReadStream {
public:
    // Bytes that are no such stream, or a damaged one, give no root
    explicit ReadStream(const QByteArray &data);
    ~ReadStream();
    Q_DISABLE_COPY_MOVE(ReadStream)

    const ThingPtr &root() const { return m_root; }

private:
    std::vector<ThingPtr> m_things;
    ThingPtr m_root;
};

}  // namespace thumbnails::objects
