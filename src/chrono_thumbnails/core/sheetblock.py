"""The block of data a thumbnail sheet carries behind its picture (D-028): the video, the moment of every thumbnail and the
rectangle it stands in, with the profile and the program settings beside them. The picture itself ends where it always ended, so
every picture viewer shows it as before and only a program that looks for the markers finds the block. The names in the block
are the ones a viewer of such sheets needs to find its own classes; they are values here and stand nowhere else (OR-7)."""
import gzip
import struct
import zlib
from dataclasses import dataclass

from chrono_thumbnails.core.dotnetformat import (BOOLEAN, DOUBLE, INT16, INT32, INT64, SINGLE, STRING, AnyObject, ClassRow,
                                                 Found, Jagged, MemberKind, Obj, ObjectArray, OwnClass, Primitive, Row,
                                                 SystemClass, Text, Writer, read_stream)

# --- Version ------------------------------------------------------------
__version__ = "sheetblock.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: Its numbers named; a value with no field raises; a damaged frame list is no block (D-034)
# v1.1.79: The block carries the names a viewer of such sheets looks its classes up by (D-028)
# v1.1.78: Initial: the block behind the sheet picture (D-028)

BEGIN, LENGTH, END = b"-VTXBGN-", b"-VTXLEN-", b"-VTXEND-"
POINT_UNIT = 3  # .NET's GraphicsUnit for a size counted in points
DEFAULT_FONT_NAME, DEFAULT_FONT_SIZE = "Arial", 9.0  # the font written when the profile gives no name or no size
LENGTH_DIGITS_ROOM = 24  # the end of a picture is searched this far back for the digits of the block's length
GZIP_WINDOW = 16 + zlib.MAX_WBITS  # zlib's window for a gzip stream, header and all
LARGEST = 16 * 1024 * 1024  # a block larger than this is damaged, whatever it says: a real one is a few thousand bytes (OR-4)
DRAWING = "System.Drawing, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b03f5f7f11d50a3a"
BEANS = "VideoThumbnailsMaker.Beans."
LIBRARY = "VideoThumbnailsMaker, Version=22.0.0.1, Culture=neutral, PublicKeyToken=null"  # the collection of code the block
# says its objects belong to; a viewer of such sheets looks its own classes up by this line together with the names above
# The field `presenceArray` holds this same grid in every sheet, whatever grid that sheet has, so it says nothing about the
# cells and we give it no meaning of our own: it carries the value it always carries (D-028).
USUAL_PRESENCE = Jagged([[1] * 8 + [0] * 4 for _ in range(4)] + [[0] * 12 for _ in range(8)])


TIMES_LIST = "System.Collections.Generic.List`1[[" + BEANS + "ChosenTimes_Shorten, " + LIBRARY + "]]"

SETTINGS_BEAN: list[tuple[str, MemberKind, object]] = [
    ("version", Text(), "6.4.0.0"),
    ("xTiles", Primitive(INT32), 7),
    ("yTiles", Primitive(INT32), 6),
    ("tileWidth", Primitive(INT32), 359),
    ("tileHeight", Primitive(INT32), 162),
    ("autoHeight", Primitive(BOOLEAN), True),
    ("fitScreen", Primitive(BOOLEAN), False),
    ("asOriginal", Primitive(BOOLEAN), False),
    ("force169", Primitive(BOOLEAN), False),
    ("gapWidth", Primitive(INT32), 5),
    ("gapHeight", Primitive(INT32), 5),
    ("specificTime", Primitive(BOOLEAN), False),
    ("specificTimestep", Primitive(SINGLE), 150.0),
    ("randomize", Primitive(BOOLEAN), False),
    ("randomizePercent", Primitive(INT32), 10),
    ("cutFirst", Primitive(BOOLEAN), True),
    ("cutFirstChoice", Primitive(INT32), 1),
    ("cutFirstPercents", Primitive(INT32), 10),
    ("cutFirstSeconds", Primitive(SINGLE), 1.0),
    ("cutLast", Primitive(BOOLEAN), True),
    ("cutLastChoice", Primitive(INT32), 1),
    ("cutLastPercents", Primitive(INT32), 10),
    ("cutLastSeconds", Primitive(SINGLE), 5.0),
    ("captureFirst", Primitive(BOOLEAN), True),
    ("captureLast", Primitive(BOOLEAN), True),
    ("considerFirst", Primitive(BOOLEAN), False),
    ("considerFirstChoice", Primitive(INT32), 0),
    ("considerFirstPercents", Primitive(INT32), 10),
    ("considerFirstSeconds", Primitive(SINGLE), 30.0),
    ("considerLast", Primitive(BOOLEAN), False),
    ("considerLastChoice", Primitive(INT32), 0),
    ("considerLastPercents", Primitive(INT32), 10),
    ("considerLastSeconds", Primitive(SINGLE), 30.0),
    ("takeShotsFirstChoice", Primitive(INT32), 1),
    ("takeShotsFirstTimesOftener", Primitive(SINGLE), 5.0),
    ("takeShotsFirstTimesRarely", Primitive(SINGLE), 5.0),
    ("takeShotsFirstSeconds", Primitive(SINGLE), 10.0),
    ("takeShotsLastChoice", Primitive(INT32), 1),
    ("takeShotsLastTimesOftener", Primitive(SINGLE), 5.0),
    ("takeShotsLastTimesRarely", Primitive(SINGLE), 5.0),
    ("takeShotsLastSeconds", Primitive(SINGLE), 10.0),
    ("multiFiles", Primitive(BOOLEAN), False),
    ("substituteBlackFrames", Primitive(BOOLEAN), False),
    ("extendMatrixForSpecificTime", Primitive(BOOLEAN), False),
    ("createTheMainPicture", Primitive(BOOLEAN), True),
    ("specificStep", Primitive(INT32), 60),
    ("specificBeg", Primitive(INT32), 0),
    ("simpleMatrixOrTemplate", Primitive(BOOLEAN), True),
    ("templateNumber", Primitive(INT32), 2),
    ("autoTemplateForSmallCountOfPictures", Primitive(BOOLEAN), False),
    ("autoTemplateRule", Primitive(INT32), 0),
    ("drawEmptyFrames", Primitive(BOOLEAN), True),
    ("whiteBorders", Primitive(BOOLEAN), False),
    ("whiteBordersSize", Primitive(INT32), 5),
    ("fullyCustomMatrix", Primitive(BOOLEAN), True),
    ("presenceArray", SystemClass("System.Int32[][]"), USUAL_PRESENCE),
    ("timelineDirection", Primitive(INT32), 1),
    ("specificEndIsSet", Primitive(BOOLEAN), False),
    ("specificEnd", Primitive(INT32), 0),
    ("bgColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("customBG", Primitive(BOOLEAN), False),
    ("customBGPath", Text(), ""),
    ("useItFor169", Primitive(BOOLEAN), False),
    ("timeStamp", Primitive(BOOLEAN), True),
    ("timeFont", OwnClass("System.Drawing.Font", DRAWING), None),
    ("timeColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("timeContour", Primitive(BOOLEAN), True),
    ("timeContourColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("timeContourType", Primitive(INT32), 0),
    ("timeOpacity", Primitive(INT32), 100),
    ("timePosition", Primitive(INT32), 2),
    ("grayScale", Primitive(BOOLEAN), False),
    ("animatedPNG", Primitive(BOOLEAN), False),
    ("animatedTileNum", Primitive(INT32), 1),
    ("animatedDuration", Primitive(INT32), 2),
    ("numberOfSections", Primitive(INT32), 1),
    ("sectionDurationChoice", Primitive(INT32), 11),
    ("sectionDuration", Primitive(SINGLE), 1.5),
    ("animationPatternChoice", Primitive(INT32), 0),
    ("animationShowTimestamp", Primitive(BOOLEAN), True),
    ("animationDynamicTimestamp", Primitive(BOOLEAN), True),
    ("dropShadow", Primitive(BOOLEAN), False),
    ("shadowColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("shadowContour", Primitive(BOOLEAN), False),
    ("shadowContourColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("shadowOpacity", Primitive(INT32), 100),
    ("shadowOffset", Primitive(INT32), 3),
    ("waterMark", Primitive(BOOLEAN), False),
    ("waterMarkPath", Text(), "Watermarks\\White_for_the_right_side.png"),
    ("waterMarkColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("waterMarkOpacity", Primitive(INT32), 20),
    ("waterMarkPosition", Primitive(INT32), 1),
    ("fileDetails", Primitive(BOOLEAN), True),
    ("detailsCaptions", Primitive(BOOLEAN), True),
    ("detailsCaptionsLanguageChoice", Primitive(INT32), 0),
    ("detailsFont", OwnClass("System.Drawing.Font", DRAWING), None),
    ("detailsColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("detailsPosition", Primitive(INT32), 0),
    ("detailsFileName", Primitive(BOOLEAN), True),
    ("detailsFileFolder", Primitive(BOOLEAN), False),
    ("detailsFileSizeGB", Primitive(BOOLEAN), False),
    ("detailsFileSize", Primitive(BOOLEAN), False),
    ("detailsFileSizeBytes", Primitive(BOOLEAN), False),
    ("detailsResolution", Primitive(BOOLEAN), True),
    ("detailsDuration", Primitive(BOOLEAN), True),
    ("detailsVideo", Primitive(BOOLEAN), False),
    ("detailsAudio", Primitive(BOOLEAN), False),
    ("detailsSubs", Primitive(BOOLEAN), False),
    ("detailsComment", Primitive(BOOLEAN), False),
    ("detailsCommentString", Text(), "Preset #1"),
    ("detailsSeparateFPS", Primitive(BOOLEAN), False),
    ("cutEdges", Primitive(BOOLEAN), False),
    ("cutStyle", Primitive(INT32), 2),
    ("strokeInside", Primitive(BOOLEAN), True),
    ("strokeInsideColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("strokeOutside", Primitive(BOOLEAN), False),
    ("strokeOutsideColor", OwnClass("System.Drawing.Color", DRAWING), None),
    ("hardcoded_times", SystemClass(TIMES_LIST), None),
]
ENVIRONMENT_BEAN: list[tuple[str, MemberKind, object]] = [
    ("fileExt1", Primitive(BOOLEAN), True),
    ("fileExt2", Primitive(BOOLEAN), True),
    ("fileExt3", Primitive(BOOLEAN), True),
    ("fileExt4", Primitive(BOOLEAN), True),
    ("fileExt5", Primitive(BOOLEAN), True),
    ("fileExt6", Primitive(BOOLEAN), True),
    ("fileExt7", Primitive(BOOLEAN), True),
    ("fileExt8", Primitive(BOOLEAN), False),
    ("fileExt9", Primitive(BOOLEAN), True),
    ("fileExt10", Primitive(BOOLEAN), True),
    ("fileExt11", Primitive(BOOLEAN), True),
    ("fileExt12", Primitive(BOOLEAN), True),
    ("fileExt13", Primitive(BOOLEAN), True),
    ("fileExt14", Primitive(BOOLEAN), True),
    ("fileExt15", Primitive(BOOLEAN), False),
    ("fileExt16", Primitive(BOOLEAN), False),
    ("fileExt17", Primitive(BOOLEAN), True),
    ("fileExt18", Primitive(BOOLEAN), True),
    ("fileExt19", Primitive(BOOLEAN), True),
    ("fileExt20", Primitive(BOOLEAN), False),
    ("fileExt21", Primitive(BOOLEAN), False),
    ("fileExt22", Primitive(BOOLEAN), False),
    ("fileExt23", Primitive(BOOLEAN), False),
    ("fileExt24", Primitive(BOOLEAN), True),
    ("fileExt25", Primitive(BOOLEAN), True),
    ("fileExt26", Primitive(BOOLEAN), False),
    ("fileExt27", Primitive(BOOLEAN), False),
    ("fileExt28", Primitive(BOOLEAN), False),
    ("fileExt29", Primitive(BOOLEAN), False),
    ("fileExt30", Primitive(BOOLEAN), False),
    ("fileExt31", Primitive(BOOLEAN), False),
    ("fileExt32", Primitive(BOOLEAN), False),
    ("fileExt33", Primitive(BOOLEAN), False),
    ("fileExt34", Primitive(BOOLEAN), False),
    ("fileExt35", Primitive(BOOLEAN), False),
    ("fileExt36", Primitive(BOOLEAN), True),
    ("fileExt37", Primitive(BOOLEAN), False),
    ("engineID", Primitive(INT32), 4),
    ("autoCrystal", Primitive(BOOLEAN), True),
    ("secondaryEngineID", Primitive(INT32), 3),
    ("formatID", Primitive(INT32), 1),
    ("animationFormatID", Primitive(INT32), 5),
    ("animationMultiThreading", Primitive(BOOLEAN), False),
    ("animationQuality", Primitive(INT32), 1),
    ("webmWithAudio", Primitive(BOOLEAN), False),
    ("singleFrameAnimation", Primitive(BOOLEAN), False),
    ("gifParams", Primitive(INT32), 0),
    ("separateTiles", Primitive(BOOLEAN), False),
    ("applyEffects", Primitive(BOOLEAN), False),
    ("applyWatermark", Primitive(BOOLEAN), False),
    ("keepOriginalSize", Primitive(BOOLEAN), True),
    ("combineInOne", Primitive(BOOLEAN), False),
    ("combineParam", Primitive(INT32), 0),
    ("horizontally", Primitive(BOOLEAN), False),
    ("substBlackFrames", Primitive(BOOLEAN), True),
    ("outputToYourFolder", Primitive(BOOLEAN), False),
    ("outputPath", Text(), ""),
    ("preserveFS", Primitive(BOOLEAN), False),
    ("addTime", Primitive(BOOLEAN), False),
    ("animategGif", Primitive(BOOLEAN), False),
    ("delay", Primitive(INT32), 2),
    ("vtxExt", Primitive(BOOLEAN), True),
    ("removeVideoExt", Primitive(BOOLEAN), False),
    ("classicOutput", Primitive(BOOLEAN), True),
    ("fixedMatrix", Primitive(BOOLEAN), False),
    ("vtmXML", Primitive(BOOLEAN), False),
    ("vtmCombinedXML", Primitive(BOOLEAN), False),
    ("vtmTXT", Primitive(BOOLEAN), False),
    ("vtmCombinedTXT", Primitive(BOOLEAN), False),
    ("vtmVTT", Primitive(BOOLEAN), False),
    ("vtmVTTString", Text(), "/assets/"),
    ("jpegQuality", Primitive(INT32), 90),
    ("langID", Primitive(INT32), 1),
    ("economyMode", Primitive(BOOLEAN), True),
    ("skipExisting", Primitive(BOOLEAN), False),
    ("itsOwnFolder", Primitive(BOOLEAN), False),
    ("restorePosition", Primitive(BOOLEAN), False),
    ("restorePositionX", Primitive(INT32), 0),
    ("restorePositionY", Primitive(INT32), 0),
    ("addRecursively_rule_for_FolderBrowser_Only", Primitive(BOOLEAN), True),
    ("txtStart", Text(), ""),
    ("txtFinish", Text(), ""),
    ("incrementalFilenames", Primitive(BOOLEAN), False),
    ("addSuffix", Primitive(BOOLEAN), False),
    ("suffix", Text(), ""),
    ("timeIsLimited", Primitive(BOOLEAN), True),
    ("timeLimit", Primitive(INT32), 6),
    ("animationTimeIsLimited", Primitive(BOOLEAN), True),
    ("animationTimeLimit", Primitive(INT32), 7),
    ("scrollableMainWindow", Primitive(BOOLEAN), False),
    ("deleteBrokenVTXInTheOutputFolder", Primitive(BOOLEAN), False),
    ("showRemotePathsForNetworkDrives", Primitive(BOOLEAN), True),
    ("theSameDateTime", Primitive(BOOLEAN), False),
    ("doubleSizedTiles", Primitive(BOOLEAN), True),
    ("displayConfirmation", Primitive(BOOLEAN), True),
    ("scheme", Primitive(INT32), 0),
    ("customFilename", Text(), ""),
    ("preventCollisions", Primitive(INT32), 0),
    ("useModernFolderBrowser", Primitive(BOOLEAN), True),
]


@dataclass
class FrameMark:
    """One thumbnail of the sheet: where it stands in the picture and what moment of the video it shows."""

    left: int
    top: int
    width: int
    height: int
    seconds: float


@dataclass
class SheetData:
    """What a sheet's block says: the video it was made from and every thumbnail on it."""

    video: str
    frames: list[FrameMark]


def _colour(argb: int) -> Obj:
    """A colour the way .NET keeps one: the four parts in one number."""
    return Obj("System.Drawing.Color", DRAWING, value_type=True, members=[
        ("name", Text(), None), ("value", Primitive(INT64), argb & 0xFFFFFFFF),
        ("knownColor", Primitive(INT16), 0), ("state", Primitive(INT16), 2)])


def _font(name: str, size: float, bold: bool) -> Obj:
    """A font the way .NET keeps one; the size is counted in points, as .NET counts it."""
    style = Obj("System.Drawing.FontStyle", DRAWING, value_type=True, members=[("value__", Primitive(INT32), 1 if bold else 0)])
    unit = Obj("System.Drawing.GraphicsUnit", DRAWING, value_type=True, members=[("value__", Primitive(INT32), POINT_UNIT)])
    return Obj("System.Drawing.Font", DRAWING, members=[
        ("Name", Text(), name), ("Size", Primitive(SINGLE), float(size)),
        ("Style", OwnClass("System.Drawing.FontStyle", DRAWING), style),
        ("Unit", OwnClass("System.Drawing.GraphicsUnit", DRAWING), unit)])


def _rectangle(left: int, top: int, width: int, height: int) -> Obj:
    return Obj("System.Drawing.Rectangle", DRAWING, value_type=True, members=[
        ("x", Primitive(INT32), left), ("y", Primitive(INT32), top),
        ("width", Primitive(INT32), width), ("height", Primitive(INT32), height)])


def colour_of(text: str) -> Obj:
    """A colour of the profile, written the way .NET keeps one; an unreadable colour becomes black, never an error (OR-4)."""
    cleaned = text.strip().lstrip("#")
    try:
        number = int(cleaned, 16)
    except ValueError:
        return _colour(0xFF000000)
    if len(cleaned) <= 6:
        return _colour(0xFF000000 | number)
    return _colour(number)


def font_of(name: str, size: float, bold: bool) -> Obj:
    """A font of the profile, written the way .NET keeps one."""
    return _font(name or DEFAULT_FONT_NAME, size if size > 0 else DEFAULT_FONT_SIZE, bold)


def _room_for(count: int) -> int:
    """The room a .NET list keeps: four places, doubled until they are enough."""
    room = 4
    while room < count:
        room *= 2
    return room


def _array_list(items: list[object]) -> Obj:
    """A list the way .NET keeps one: a row with room to spare, and how much of it is used."""
    room = _room_for(len(items))
    places: list[object] = list(items) + [None] * (room - len(items))
    return Obj("System.Collections.ArrayList", "", members=[
        ("_items", ObjectArray(), Row(places, AnyObject())),
        ("_size", Primitive(INT32), len(items)), ("_version", Primitive(INT32), len(items))])


def _times_list() -> Obj:
    times = BEANS + "ChosenTimes_Shorten"
    return Obj(TIMES_LIST, "", members=[
        ("_items", OwnClass(times + "[]", LIBRARY), ClassRow([], times, LIBRARY)),
        ("_size", Primitive(INT32), 0), ("_version", Primitive(INT32), 1)])


def _bean(name: str, layout: list[tuple[str, MemberKind, object]], values: dict[str, object]) -> Obj:
    """One of the two big beans: every field of the layout, with our value where we have one and the usual value where we
    have none, so the row of fields is always the same and always complete."""
    unknown = values.keys() - {field_name for field_name, _kind, _usual in layout}
    if unknown:  # a value with no field in the layout would be lost without a word: a fault of the program (D-034)
        raise ValueError(f"{name} has no field for {sorted(unknown)}")
    members: list[tuple[str, MemberKind, object]] = []
    for field_name, kind, usual in layout:
        value = values.get(field_name, usual)
        if isinstance(kind, Primitive) and kind.kind != STRING and value is None:
            value = usual if usual is not None else 0
        members.append((field_name, kind, value))
    return Obj(BEANS + name, LIBRARY, members=members)


def make_block(video: str, frames: list[FrameMark], profile_values: dict[str, object],
               program_values: dict[str, object]) -> bytes:
    """The whole block, markers and all, ready to be put behind a picture."""
    places = [Obj(BEANS + "PictureSizeVTM", LIBRARY, members=[
        ("<rect>k__BackingField", OwnClass("System.Drawing.Rectangle", DRAWING),
         _rectangle(frame.left, frame.top, frame.width, frame.height)),
        ("<marked>k__BackingField", Primitive(INT32), 0),
        ("<pathToVideo>k__BackingField", Text(), video),
        ("time", Primitive(DOUBLE), float(frame.seconds)),
        ("<reserved>k__BackingField", Primitive(INT64), 0),
        ("<reserved2>k__BackingField", Primitive(INT64), 0),
        ("cts", OwnClass(BEANS + "ChosenTimes_Shorten", LIBRARY), None)]) for frame in frames]
    settings = _bean("SettingsBean", SETTINGS_BEAN, {**profile_values, "hardcoded_times": _times_list()})
    environment = _bean("EnvironmentBean", ENVIRONMENT_BEAN, program_values)
    root = Obj(BEANS + "VTXBean", LIBRARY, members=[
        ("<collection>k__BackingField", SystemClass("System.Collections.ArrayList"), _array_list([video])),
        ("<reserved>k__BackingField", Primitive(INT64), 0),
        ("picturesSizes", SystemClass("System.Collections.ArrayList"), _array_list(list(places))),
        ("options", OwnClass(BEANS + "SettingsBean", LIBRARY), settings),
        ("settings", OwnClass(BEANS + "EnvironmentBean", LIBRARY), environment),
        ("sideAnimationFile", Primitive(BOOLEAN), False)])
    stream = Writer(LIBRARY).stream(root)
    packed = gzip.compress(stream)
    body = struct.pack("<i", len(stream)) + packed
    return BEGIN + body + LENGTH + str(len(body)).encode("ascii") + END


def read_block(data: bytes) -> SheetData | None:
    """What the block behind a picture says, or nothing at all when the picture carries none, or a damaged one (OR-4)."""
    try:
        if not data.endswith(END):
            return None
        tail = data[-(len(END) + LENGTH_DIGITS_ROOM):]
        digits = tail[tail.rindex(LENGTH) + len(LENGTH):len(tail) - len(END)].decode("ascii")
        size = int(digits)
        stop = len(data) - len(END) - len(digits) - len(LENGTH)
        body = data[stop - size:stop]
        if len(body) != size or size < 5 or data[stop - size - len(BEGIN):stop - size] != BEGIN:
            return None  # a block holds at least the four bytes of its length and something packed
        told = struct.unpack("<i", body[:4])[0]
        if told <= 0 or told > LARGEST:
            return None
        unpacked = zlib.decompressobj(GZIP_WINDOW).decompress(body[4:], told)
        if len(unpacked) != told:
            return None  # the block says one length and holds another: damaged
        root = read_stream(unpacked)
    except (ValueError, OSError, IndexError, MemoryError, struct.error, zlib.error):
        return None
    if root is None or not root.name.endswith("VTXBean"):
        return None
    return _sheet_data(root)


def _sheet_data(root: Found) -> SheetData | None:
    sizes = root.thing("picturesSizes")
    video = ""
    collection = root.thing("<collection>k__BackingField")
    if collection is not None:
        items = collection.members.get("_items")
        if isinstance(items, list) and items and isinstance(items[0], str):
            video = items[0]
    frames: list[FrameMark] = []
    if sizes is not None:
        items = sizes.members.get("_items")
        used = sizes.whole("_size", -1)
        if used < 0:
            return None  # a list of frames without its length, or with one below zero: damaged (OR-4, D-034)
        if isinstance(items, list):
            for item in items[:used]:
                if not isinstance(item, Found):
                    continue
                rect = item.thing("<rect>k__BackingField")
                if rect is None or not all(type(rect.members.get(side)) is int for side in ("x", "y", "width", "height")):
                    continue  # a frame whose place is not four whole numbers is no frame (OR-4, D-034)
                frames.append(FrameMark(rect.whole("x"), rect.whole("y"), rect.whole("width"), rect.whole("height"),
                                        item.number("time")))
                if not video:
                    video = item.line("<pathToVideo>k__BackingField")
    return SheetData(video, frames)
