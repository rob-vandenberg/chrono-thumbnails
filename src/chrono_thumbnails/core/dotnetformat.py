"""Writes and reads the stream a .NET program's BinaryFormatter makes, so a thumbnail sheet can carry its data the way the
reference program's sheets do (D-028). Only the records that block needs are here, nothing more.

A stream is a row of records. Every object gets a number; a second mention of the same object is a reference to that number.
The kinds of value a member can hold are told once, in the record of its class, and the values follow in that same order."""
import struct
from enum import IntEnum
from dataclasses import dataclass, field
from typing import Union

# --- Version ------------------------------------------------------------
__version__ = "dotnetformat.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: The record kinds and member kinds of the stream are named; a value of the wrong kind raises instead of becoming 0 (D-034)
# v1.1.78: Initial: the block behind a sheet picture (D-028)

BOOLEAN, BYTE, DOUBLE, INT16, INT32, INT64, SINGLE, STRING = 1, 2, 6, 7, 8, 9, 11, 18
MOST_PLACES = 1_000_000  # a row of a stream never holds more places than this; beyond it the stream is damaged (OR-4)
MOST_THINGS = 1_000_000  # nor does a whole stream hold more objects, lines of text and places than this; it leaves
                         # room for far more thumbnails than a sheet can ever hold, so what we write we can always read (OR-4)
MOST_RANKS = 32  # nor does a row of rows have more ranks than this (OR-4)
_FIXED = {BOOLEAN: ("<?", 1), BYTE: ("<B", 1), DOUBLE: ("<d", 8), INT16: ("<h", 2), INT32: ("<i", 4),
          INT64: ("<q", 8), SINGLE: ("<f", 4)}



class Record(IntEnum):
    """The kinds of record of the binary stream .NET writes, by the numbers its format gives them (D-034)."""
    HEADER = 0
    CLASS_WITH_ID = 1  # an object of a class told before
    SYSTEM_CLASS = 4  # a class of .NET itself, with its members and their kinds
    CLASS = 5  # a class of a collection of code, with its members and their kinds
    OBJECT_STRING = 6
    BINARY_ARRAY = 7
    MEMBER_PRIMITIVE = 8  # a plain value standing alone
    REFERENCE = 9  # an object told elsewhere in the stream
    NULL = 10
    END = 11
    LIBRARY = 12  # a collection of code
    NULL_MULTIPLE_256 = 13  # up to 255 nulls in a row
    NULL_MULTIPLE = 14
    ARRAY_PRIMITIVE = 15
    ARRAY_OBJECT = 16
    ARRAY_STRING = 17


SINGLE_ARRAY, JAGGED_ARRAY = 0, 1  # the shape of a binary array record


class KindCode(IntEnum):
    """The kind of a member, as a class record tells it."""
    PRIMITIVE = 0
    STRING = 1
    OBJECT = 2
    SYSTEM_CLASS = 3
    CLASS = 4
    OBJECT_ARRAY = 5
    STRING_ARRAY = 6
    PRIMITIVE_ARRAY = 7

@dataclass(frozen=True)
class Primitive:
    """A member that holds a number or a yes-or-no of its own, written where it stands."""

    kind: int


@dataclass(frozen=True)
class Text:
    """A member that holds a line of text."""


@dataclass(frozen=True)
class SystemClass:
    """A member that holds an object of a class of .NET itself."""

    name: str


@dataclass(frozen=True)
class OwnClass:
    """A member that holds an object of a class that lives in a named collection of code."""

    name: str
    library: str


@dataclass(frozen=True)
class AnyObject:
    """A member that may hold any object at all."""


@dataclass(frozen=True)
class ObjectArray:
    """A member that holds a row of objects."""


@dataclass(frozen=True)
class PrimitiveArray:
    """A member that holds a row of numbers."""

    kind: int


MemberKind = Union[Primitive, Text, SystemClass, OwnClass, AnyObject, ObjectArray, PrimitiveArray]


@dataclass
class Obj:
    """One object: the name of its class, whether the class is the program's own, and its members in their order."""

    name: str
    library: str  # the collection of code the class lives in; empty for a class of .NET itself
    members: list[tuple[str, MemberKind, object]] = field(default_factory=list)
    value_type: bool = False  # a value type is numbered backwards, as .NET numbers it


@dataclass
class Row:
    """A row of objects or of numbers, written as one record."""

    items: list[object]
    kind: MemberKind


@dataclass
class ClassRow:
    """A row whose places all hold objects of one class, written as .NET writes such a row."""

    items: list[object]
    name: str
    library: str


@dataclass
class Jagged:
    """A row of rows of numbers, as `int[][]` is in .NET."""

    rows: list[list[int]]
    kind: int = INT32


def _length(number: int) -> bytes:
    out = bytearray()
    while True:
        part = number & 0x7F
        number >>= 7
        out.append(part | (0x80 if number else 0))
        if not number:
            return bytes(out)


def _text(value: str) -> bytes:
    raw = value.encode("utf-8", "replace")  # a lone half of a character pair never stops a sheet (OR-4)
    return _length(len(raw)) + raw


class Writer:
    """Makes the bytes of a stream, the way .NET's own writer makes them: the root object first, and every object a member
    points at written after it, in the order the members were met. A member that holds an object says only its number; the
    object itself follows further on. Numbers, lines of text and value types stand where their member stands."""

    def __init__(self, library: str) -> None:
        self.library = library
        self._out = bytearray()
        self._next = 1  # one counter for objects, collections of code and value types, as .NET counts them
        self._classes: dict[str, int] = {}  # the class's name -> the object that told its members first
        self._numbers: dict[int, int] = {}  # the object itself -> its number
        self._texts: dict[str, int] = {}  # a line of text is written once and mentioned after that
        self._libraries: dict[str, int] = {}
        self._waiting: list[object] = []  # the objects still to be written, in the order they were met

    def stream(self, root: Obj) -> bytes:
        self._out += bytes([Record.HEADER]) + struct.pack("<iiii", 1, -1, 1, 0)  # the header: the root is object 1
        self._numbers[id(root)] = self._take()
        self._library(self.library)
        self._write(root)
        while self._waiting:
            self._write(self._waiting.pop(0))
        self._out += bytes([Record.END])  # the end of the stream
        return bytes(self._out)

    def _take(self) -> int:
        number = self._next
        self._next += 1
        return number

    def _library(self, name: str) -> int:
        """The number of a collection of code, told once in the stream before it is used."""
        known = self._libraries.get(name)
        if known is not None:
            return known
        number = self._take()
        self._libraries[name] = number
        self._out += bytes([Record.LIBRARY]) + struct.pack("<i", number) + _text(name)
        return number

    def _primitive(self, kind: int, value: object) -> None:
        if kind == STRING:
            self._out += _text(str(value))
            return
        shape, _size = _FIXED[kind]
        try:
            self._out += struct.pack(shape, value)
        except (struct.error, OverflowError, TypeError):  # a value too large for its room never stops a sheet (OR-4)
            self._out += struct.pack(shape, _at_the_edge(shape, value))

    def _later(self, thing: object) -> int:
        """The number of an object a member points at; the object itself is written when its turn comes."""
        known = self._numbers.get(id(thing))
        if known is not None:
            return known
        number = self._take()
        self._numbers[id(thing)] = number
        self._waiting.append(thing)
        return number

    def _write(self, thing: object) -> None:
        if isinstance(thing, Obj):
            self._object(thing, self._numbers[id(thing)])
        elif isinstance(thing, Row):
            self._row(thing, self._numbers[id(thing)])
        elif isinstance(thing, ClassRow):
            self._class_row(thing, self._numbers[id(thing)])
        elif isinstance(thing, Jagged):
            self._jagged(thing, self._numbers[id(thing)])

    def _object(self, thing: Obj, number: int) -> None:
        # every collection of code is told before the record that uses it, never in the middle of one
        if thing.library:
            self._library(thing.library)
        for _name, kind, _value in thing.members:
            if isinstance(kind, OwnClass):
                self._library(kind.library)
        first = self._classes.get(thing.name)
        if first is not None:
            self._out += bytes([Record.CLASS_WITH_ID]) + struct.pack("<ii", number, first)
        else:
            self._classes[thing.name] = number
            self._out += bytes([5 if thing.library else 4]) + struct.pack("<i", number)
            self._out += _text(thing.name) + struct.pack("<i", len(thing.members))
            for name, _kind, _value in thing.members:
                self._out += _text(name)
            for _name, kind, _value in thing.members:
                self._out += bytes([_kind_code(kind)])
            for _name, kind, _value in thing.members:
                self._out += self._kind_extra(kind)
            if thing.library:
                self._out += struct.pack("<i", self._libraries[thing.library])
        for _name, kind, value in thing.members:
            self._value(kind, value)

    def _row(self, row: Row, number: int) -> None:
        if isinstance(row.kind, PrimitiveArray):
            self._out += bytes([Record.ARRAY_PRIMITIVE]) + struct.pack("<ii", number, len(row.items)) + bytes([row.kind.kind])
            for item in row.items:
                self._primitive(row.kind.kind, item)
            return
        self._out += bytes([Record.ARRAY_OBJECT]) + struct.pack("<ii", number, len(row.items))
        empty = 0
        for item in row.items:
            if item is None:  # empty places in a row are counted, not written one by one, as .NET writes them
                empty += 1
                continue
            self._empty(empty)
            empty = 0
            self._value(AnyObject(), item)
        self._empty(empty)

    def _class_row(self, row: ClassRow, number: int) -> None:
        self._library(row.library)
        self._out += bytes([Record.BINARY_ARRAY]) + struct.pack("<i", number) + bytes([SINGLE_ARRAY]) + struct.pack("<ii", 1, len(row.items))
        self._out += bytes([Record.SYSTEM_CLASS]) + _text(row.name) + struct.pack("<i", self._libraries[row.library])
        empty = 0
        for item in row.items:
            if item is None:
                empty += 1
                continue
            self._empty(empty)
            empty = 0
            self._value(AnyObject(), item)
        self._empty(empty)

    def _empty(self, count: int) -> None:
        if not count:
            return
        if count == 1:
            self._out += bytes([Record.NULL])
        elif count < 256:
            self._out += bytes([13, count])
        else:
            self._out += bytes([Record.NULL_MULTIPLE]) + struct.pack("<i", count)

    def _jagged(self, jagged: Jagged, number: int) -> None:
        self._out += bytes([Record.BINARY_ARRAY]) + struct.pack("<i", number) + bytes([JAGGED_ARRAY]) + struct.pack("<ii", 1, len(jagged.rows))
        self._out += bytes([7, jagged.kind])  # every place holds a row of numbers
        for row in jagged.rows:
            self._value(AnyObject(), Row(list(row), PrimitiveArray(jagged.kind)))

    def _value(self, kind: MemberKind, value: object) -> None:
        if isinstance(kind, Primitive):
            self._primitive(kind.kind, value)
            return
        if value is None:
            self._out += bytes([Record.NULL])
            return
        if isinstance(value, str):
            known = self._texts.get(value)
            if known is not None:
                self._out += bytes([Record.REFERENCE]) + struct.pack("<i", known)
                return
            number = self._take()
            self._texts[value] = number
            self._out += bytes([Record.OBJECT_STRING]) + struct.pack("<i", number) + _text(value)
            return
        if isinstance(value, Obj) and value.value_type:  # a value type stands where its member stands, counted backwards
            number = self._numbers.get(id(value))
            if number is None:
                number = -self._take()
                self._numbers[id(value)] = number
            self._object(value, number)
            return
        if isinstance(value, (Obj, Row, ClassRow, Jagged)):
            self._out += bytes([Record.REFERENCE]) + struct.pack("<i", self._later(value))
            return
        raise TypeError(f"a value of this kind cannot be written: {type(value)!r}")

    def _kind_extra(self, kind: MemberKind) -> bytes:
        if isinstance(kind, Primitive):
            return bytes([kind.kind])
        if isinstance(kind, PrimitiveArray):
            return bytes([kind.kind])
        if isinstance(kind, SystemClass):
            return _text(kind.name)
        if isinstance(kind, OwnClass):
            return _text(kind.name) + struct.pack("<i", self._library(kind.library))
        return b""


def _at_the_edge(shape: str, value: object) -> object:
    """The largest value of this kind that still fits, with the sign of the value that did not fit."""
    if not isinstance(value, (int, float)):  # only a number can be too large; anything else is a fault of the program (D-034)
        raise TypeError(f"{value!r} is no number for {shape}")
    if shape in ("<f", "<d"):
        number = float(value)
        largest = 3.4028234663852886e38 if shape == "<f" else 1.7976931348623157e308
        return largest if number > 0 else -largest
    whole = int(value)
    bits = {"<?": 1, "<B": 8, "<h": 16, "<i": 32, "<q": 64}[shape]
    if shape in ("<?", "<B"):
        return max(0, min((1 << bits) - 1, whole))
    edge = 1 << (bits - 1)
    return max(-edge, min(edge - 1, whole))


def _kind_code(kind: MemberKind) -> KindCode:
    if isinstance(kind, Primitive):
        return KindCode.PRIMITIVE
    if isinstance(kind, Text):
        return KindCode.STRING
    if isinstance(kind, AnyObject):
        return KindCode.OBJECT
    if isinstance(kind, SystemClass):
        return KindCode.SYSTEM_CLASS
    if isinstance(kind, OwnClass):
        return KindCode.CLASS
    if isinstance(kind, ObjectArray):
        return KindCode.OBJECT_ARRAY
    return KindCode.PRIMITIVE_ARRAY


@dataclass
class Found:
    """An object read back from a stream: the name of its class and its members by name."""

    name: str
    members: dict[str, object] = field(default_factory=dict)

    def whole(self, name: str, fallback: int = 0) -> int:
        value = self.members.get(name)
        return value if isinstance(value, int) and not isinstance(value, bool) else fallback

    def number(self, name: str, fallback: float = 0.0) -> float:
        value = self.members.get(name)
        return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else fallback

    def line(self, name: str) -> str:
        value = self.members.get(name)
        return value if isinstance(value, str) else ""

    def thing(self, name: str) -> "Found | None":
        value = self.members.get(name)
        return value if isinstance(value, Found) else None


class _Reader:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.at = 0
        self.objects: dict[int, object] = {}
        self.things = 0  # how much the stream has asked for so far
        self.classes: dict[int, tuple[str, list[str], list[MemberKind]]] = {}
        self.root = 0

    def count(self, things: int) -> None:
        """Keeps a damaged or hostile stream from asking for more room than any sheet ever needs (OR-4)."""
        self.things += things
        if self.things > MOST_THINGS:
            raise ValueError("a stream that holds more than any sheet ever holds")

    def byte(self) -> int:
        value = self.data[self.at]
        self.at += 1
        return value

    def whole(self) -> int:
        value = struct.unpack_from("<i", self.data, self.at)[0]
        self.at += 4
        return int(value)

    def length(self) -> int:
        """The length of a line of text. .NET writes it in five bytes at most; a longer one is a damaged stream, and reading
        it on and on would cost more and more time for every byte (OR-4)."""
        number, shift = 0, 0
        for _byte in range(5):
            part = self.byte()
            number |= (part & 0x7F) << shift
            shift += 7
            if not part & 0x80:
                return number
        raise ValueError("a length of more than five bytes")

    def text(self) -> str:
        size = self.length()
        value = self.data[self.at:self.at + size].decode("utf-8")
        self.at += size
        return value

    def primitive(self, kind: int) -> object:
        if kind == STRING:
            return self.text()
        shape, size = _FIXED[kind]
        value = struct.unpack_from(shape, self.data, self.at)[0]
        self.at += size
        return value

    def kinds(self, count: int) -> list[MemberKind]:
        codes = [self.byte() for _ in range(count)]
        out: list[MemberKind] = []
        for code in codes:
            if code == KindCode.PRIMITIVE:
                out.append(Primitive(self.byte()))
            elif code == KindCode.PRIMITIVE_ARRAY:
                out.append(PrimitiveArray(self.byte()))
            elif code == KindCode.SYSTEM_CLASS:
                out.append(SystemClass(self.text()))
            elif code == KindCode.CLASS:
                name = self.text()
                self.whole()
                out.append(OwnClass(name, ""))
            elif code == KindCode.STRING:
                out.append(Text())
            elif code == KindCode.OBJECT_ARRAY:
                out.append(ObjectArray())
            else:
                out.append(AnyObject())
        return out

    def value(self, kind: MemberKind) -> object:
        if isinstance(kind, Primitive):
            return self.primitive(kind.kind)
        return self.any()

    def any(self) -> object:
        record = self.byte()
        if record == Record.REFERENCE:
            return _Later(self.whole())  # the object itself may still be further on in the stream
        if record == Record.NULL:
            return None
        if record == Record.NULL_MULTIPLE_256:
            return _Skip(self.byte())
        if record == Record.NULL_MULTIPLE:
            return _Skip(self.whole())
        if record == Record.MEMBER_PRIMITIVE:
            return self.primitive(self.byte())
        if record == Record.LIBRARY:  # a collection of code may be told right where the object that needs it stands
            self.record(record)
            return self.any()
        return self.record(record)

    def record(self, record: int) -> object:
        if record == Record.HEADER:
            self.root = self.whole()
            self.whole(), self.whole(), self.whole()
            return None
        if record == Record.LIBRARY:
            self.whole()
            self.text()
            return None
        if record in (Record.SYSTEM_CLASS, Record.CLASS):
            number = self.whole()
            name = self.text()
            count = self.whole()
            if count < 0 or count > MOST_PLACES:  # a real class has about a hundred members, never millions (OR-4)
                raise ValueError(f"a class of {count} members")
            self.count(count)
            names = [self.text() for _ in range(count)]
            kinds = self.kinds(count)
            if record == Record.CLASS:
                self.whole()
            self.count(1)
            self.classes[number] = (name, names, kinds)
            return self.fill(number, name, names, kinds)
        if record == Record.CLASS_WITH_ID:
            number, told = self.whole(), self.whole()
            name, names, kinds = self.classes[told]
            return self.fill(number, name, names, kinds)
        if record == Record.OBJECT_STRING:
            number = self.whole()
            self.count(1)
            value = self.text()
            self.objects[number] = value
            return value
        if record in (Record.ARRAY_OBJECT, Record.ARRAY_STRING):
            number, count = self.whole(), self.whole()
            self.count(1)
            items = self.places(count)
            self.objects[number] = items
            return items
        if record == Record.ARRAY_PRIMITIVE:
            number, count = self.whole(), self.whole()
            if count < 0 or count > MOST_PLACES:
                raise ValueError(f"a row of {count} numbers")
            self.count(count + 1)
            kind = self.byte()
            items = [self.primitive(kind) for _ in range(count)]
            self.objects[number] = items
            return items
        if record == Record.BINARY_ARRAY:
            return self.rows()
        raise ValueError(f"a record of kind {record} stands in the stream")

    def rows(self) -> object:
        number = self.whole()
        shape = self.byte()
        rank = self.whole()
        if rank < 1 or rank > MOST_RANKS:  # a real row of rows has one or two ranks, never thousands (OR-4)
            raise ValueError(f"a row of {rank} ranks")
        sizes = [self.whole() for _ in range(rank)]
        if shape in (3, 4, 5):
            for _ in range(rank):
                self.whole()
        kind = self.kinds_one()
        total = 1
        for size in sizes:
            if size < 0:
                raise ValueError(f"a row of {size} places")
            total *= size
            if total > MOST_PLACES:  # checked while they are counted, never after a number that grew and grew
                raise ValueError(f"a row of {total} places")
        self.count(total)
        self.count(1)
        items = [self.value(kind) for _ in range(total)] if isinstance(kind, Primitive) else self.places(total)
        self.objects[number] = items
        return items

    def places(self, count: int) -> list[object]:
        """The places of a row: a run of empty places is written once and counts for several places. A row that says it holds
        more places than any sheet ever has, or a run longer than the row's own room, is a damaged stream (OR-4): neither may
        make the program ask for room it does not have."""
        if count < 0 or count > MOST_PLACES:
            raise ValueError(f"a row of {count} places")
        self.count(count)
        out: list[object] = []
        while len(out) < count:
            item = self.any()
            if isinstance(item, _Skip):
                if item.count < 0:
                    raise ValueError("a run of less than no places")
                out.extend([None] * min(item.count, count - len(out)))  # never more than the row's own room
            else:
                out.append(item)
        return out

    def kinds_one(self) -> MemberKind:
        return self.kinds(1)[0]

    def fill(self, number: int, name: str, names: list[str], kinds: list[MemberKind]) -> Found:
        self.count(1 + len(names))
        found = Found(name)
        self.objects[number] = found
        for member_name, kind in zip(names, kinds, strict=False):
            found.members[member_name] = self.value(kind)
        return found


@dataclass
class _Later:
    """A mention of an object that stands elsewhere in the stream; filled in when the whole stream is read."""

    number: int


@dataclass
class _Skip:
    """Several empty places in a row, as .NET writes them."""

    count: int


def _settle(objects: dict[int, object]) -> None:
    """Puts every mention of an object in the place of that mention, now that the whole stream is read."""
    done: set[int] = set()

    def pick(value: object) -> object:
        return objects.get(value.number) if isinstance(value, _Later) else value

    def walk(thing: object) -> None:
        if id(thing) in done:
            return
        done.add(id(thing))
        if isinstance(thing, Found):
            for name, value in thing.members.items():
                thing.members[name] = pick(value)
                walk(thing.members[name])
        elif isinstance(thing, list):
            for place, value in enumerate(thing):
                thing[place] = pick(value)
                walk(thing[place])

    for thing in list(objects.values()):
        walk(thing)


def read_stream(data: bytes) -> Found | None:
    """The root object of a stream, or nothing when the bytes are not a stream of this kind or are damaged."""
    reader = _Reader(data)
    try:
        while True:
            record = reader.byte()
            if record == Record.END:
                break
            reader.record(record)
        _settle(reader.objects)
    except (IndexError, ValueError, KeyError, struct.error, UnicodeDecodeError, RecursionError):
        return None
    root = reader.objects.get(reader.root)
    return root if isinstance(root, Found) else None
