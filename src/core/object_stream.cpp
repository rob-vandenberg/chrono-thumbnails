// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/object_stream.h"

#include <algorithm>

// --- Version ------------------------------------------------------------
// object_stream.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails::objects {

Kind primitive(Primitive kind) { return {KindCode::Primitive, kind, {}, {}}; }
Kind text() { return {KindCode::Text, 0, {}, {}}; }
Kind anyObject() { return {}; }
Kind objectArray() { return {KindCode::ObjectArray, 0, {}, {}}; }
Kind systemClass(const QString &name) { return {KindCode::SystemClass, 0, name, {}}; }
Kind ownClass(const QString &name, const QString &library) { return {KindCode::OwnClass, 0, name, library}; }

ThingPtr object(const QString &name, const QString &library, std::vector<Member> members, bool valueType)
{
    auto made = std::make_shared<Thing>();
    made->name = name;
    made->library = library;
    made->members = std::move(members);
    made->valueType = valueType;
    return made;
}

ThingPtr row(std::vector<Value> items)
{
    auto made = std::make_shared<Thing>();
    made->form = Thing::Form::Row;
    made->items = std::move(items);
    return made;
}

const Value *Thing::member(QStringView memberName) const
{
    // The last one counts when a damaged stream gives a name twice
    const auto found = std::find_if(members.rbegin(), members.rend(), [&](const Member &one) { return one.name == memberName; });
    return found == members.rend() ? nullptr : &found->value;
}

ThingPtr Thing::thing(QStringView memberName) const
{
    const Value *value = member(memberName);
    const ThingPtr *found = value ? std::get_if<ThingPtr>(value) : nullptr;
    return found && *found && (*found)->form == Form::Object ? *found : nullptr;
}

std::optional<qint64> Thing::whole(QStringView memberName) const
{
    const Value *value = member(memberName);
    const qint64 *found = value ? std::get_if<qint64>(value) : nullptr;
    return found ? std::optional(*found) : std::nullopt;
}

double Thing::real(QStringView memberName) const
{
    const Value *value = member(memberName);
    const double *found = value ? std::get_if<double>(value) : nullptr;
    return found ? *found : double(whole(memberName).value_or(0));
}

QString Thing::line(QStringView memberName) const
{
    const Value *value = member(memberName);
    const QString *found = value ? std::get_if<QString>(value) : nullptr;
    return found ? *found : QString();
}

}  // namespace thumbnails::objects
