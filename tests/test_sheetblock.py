"""The block a sheet carries behind its picture (D-028)."""
import gzip
import io
import struct
import time
import tracemalloc

from chrono_thumbnails.core.dotnetformat import (INT32, MOST_PLACES, AnyObject, Obj, ObjectArray, Primitive, Row, Text,
                                                 Writer, read_stream)
from chrono_thumbnails.core.sheetblock import (BEGIN, END, ENVIRONMENT_BEAN, LENGTH, SETTINGS_BEAN, FrameMark,
                                                make_block, read_block)

# --- Version ------------------------------------------------------------
__version__ = "test_sheetblock.py 2.0.100"

# --- Version history ----------------------------------------------------
# v2.0.100: The block reads the merged choices of the profile and the program (D-029)
# v1.1.79: A sheet carries the names a viewer looks its classes up by (D-028)
# v1.1.78: Initial: the block behind the sheet picture (D-028)

PICTURE = b"\xff\xd8\xff\xe0 a picture that ends here \xff\xd9"
THUMBNAIL_CLASS = b"PictureSizeVTM"  # the class of one thumbnail, as a viewer of such sheets looks it up (OR-7)
MARKS = [FrameMark(6, 118, 359, 201, 1.0), FrameMark(370, 118, 359, 201, 3.5), FrameMark(734, 118, 359, 201, 61.25)]


def a_block() -> bytes:
    return make_block("/videos/clip.mp4", MARKS, {"xTiles": 7, "yTiles": 6}, {"jpegQuality": 92})


def test_the_block_says_the_video_and_every_frames_place_and_moment() -> None:
    # D-028: what the block is for: a program can start the video at the moment of the frame that was clicked
    read = read_block(PICTURE + a_block())
    assert read is not None
    assert read.video == "/videos/clip.mp4"
    assert [(mark.left, mark.top, mark.width, mark.height, mark.seconds) for mark in read.frames] == \
           [(mark.left, mark.top, mark.width, mark.height, mark.seconds) for mark in MARKS]


def test_the_picture_keeps_its_own_end_so_every_viewer_shows_it() -> None:
    # D-028: the block stands behind the picture, so a picture viewer reads the picture and stops before the block
    whole = PICTURE + a_block()
    assert whole.startswith(PICTURE)
    assert whole[len(PICTURE):len(PICTURE) + len(BEGIN)] == BEGIN
    assert whole.endswith(END)


def test_the_length_of_the_block_stands_at_its_end() -> None:
    # D-028: a reader finds the block by the last bytes of the file, without reading the picture
    whole = PICTURE + a_block()
    digits = whole[whole.rindex(LENGTH) + len(LENGTH):-len(END)].decode("ascii")
    assert int(digits) == len(whole) - len(PICTURE) - len(BEGIN) - len(LENGTH) - len(digits) - len(END)


def test_a_picture_without_a_block_a_damaged_one_and_a_cut_one_give_nothing() -> None:
    # OR-4: a bad file fails only itself; reading a block never raises
    whole = PICTURE + a_block()
    assert read_block(PICTURE) is None
    assert read_block(b"") is None
    assert read_block(whole[:len(whole) // 2]) is None  # cut off in the middle
    assert read_block(whole[:-300] + whole[-20:]) is None  # a piece taken out of the packed part
    assert read_block(whole[:-len(END)] + b"-VTXEND-".replace(b"D", b"X")) is None
    assert read_block(PICTURE + BEGIN + b"not packed at all" + LENGTH + b"17" + END) is None
    assert read_block(PICTURE + BEGIN + b"x" + LENGTH + b"99999" + END) is None  # a length that is not there


def test_a_sheet_without_frames_has_nothing_to_say() -> None:
    # D-028: a block with no frame at all still reads, and says no frame
    read = read_block(PICTURE + make_block("/videos/clip.mp4", [], {}, {}))
    assert read is not None and read.frames == [] and read.video == "/videos/clip.mp4"


def test_a_block_of_another_program_with_other_names_is_read_too() -> None:
    # D-028: the names in the block belong to the program that wrote it; a reader goes by what the block holds
    frames = Obj("Other.Beans.Thumbnail", "Other, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null", members=[
        ("<rect>k__BackingField", AnyObject(), Obj("System.Drawing.Rectangle", "Drawing, Version=1.0.0.0", value_type=True,
                                                   members=[("x", Primitive(INT32), 5), ("y", Primitive(INT32), 7),
                                                            ("width", Primitive(INT32), 90), ("height", Primitive(INT32), 50)])),
        ("<pathToVideo>k__BackingField", Text(), "/elsewhere/film.mkv"),
        ("time", Primitive(6), 12.5)])
    sizes = Obj("System.Collections.ArrayList", "", members=[
        ("_items", ObjectArray(), Row([frames], AnyObject())), ("_size", Primitive(INT32), 1),
        ("_version", Primitive(INT32), 1)])
    root = Obj("Other.Beans.VTXBean", "Other, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null", members=[
        ("picturesSizes", AnyObject(), sizes)])
    stream = Writer("Other, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null").stream(root)
    body = struct.pack("<i", len(stream)) + gzip.compress(stream)
    block = BEGIN + body + LENGTH + str(len(body)).encode("ascii") + END
    read = read_block(PICTURE + block)
    assert read is not None and read.video == "/elsewhere/film.mkv"
    assert [(mark.left, mark.top, mark.width, mark.height, mark.seconds) for mark in read.frames] == [(5, 7, 90, 50, 12.5)]


def test_what_is_written_can_be_read_back_object_for_object() -> None:
    # D-028: the writer and the reader of the stream are two sides of the same format
    inner = Obj("Own.Thing", "Own, Version=1.0.0.0", members=[("count", Primitive(INT32), 42), ("name", Text(), "a name")])
    root = Obj("Own.Root", "Own, Version=1.0.0.0", members=[
        ("thing", AnyObject(), inner), ("again", AnyObject(), inner),  # the same object twice: the second is a mention
        ("empty", Text(), None), ("row", ObjectArray(), Row(["one", None, "three"], AnyObject()))])
    found = read_stream(Writer("Own, Version=1.0.0.0").stream(root))
    assert found is not None and found.name == "Own.Root"
    thing = found.thing("thing")
    assert thing is not None and thing.whole("count") == 42 and thing.line("name") == "a name"
    assert found.members["again"] is thing  # the same object, not a copy
    assert found.members["empty"] is None and found.members["row"] == ["one", None, "three"]


def test_bytes_that_are_no_stream_at_all_give_nothing() -> None:
    # OR-4: whatever stands in the file, reading it never raises
    assert read_stream(b"") is None
    assert read_stream(b"\x00 not a stream at all") is None
    assert read_stream(bytes(range(256))) is None


def test_the_objects_stand_behind_the_root_as_dotnet_writes_them() -> None:
    # D-028: a member that holds an object says its number and the object follows later; a reader of .NET's own kind needs
    # that order, and loses the lists when they stand inside the object that points at them
    stream = gzip.decompress(a_block()[len(BEGIN) + 4:-len(END) - len(LENGTH) - 4])
    assert stream.index(b"EnvironmentBean") < stream.index(THUMBNAIL_CLASS)  # first the root's own members, then the rest
    assert stream.index(b"SettingsBean") < stream.index(THUMBNAIL_CLASS)


def test_the_video_is_written_once_however_many_frames_there_are() -> None:
    # D-028: a line of text is written once and mentioned after that, as .NET writes it
    marks = [FrameMark(10 * number, 0, 9, 9, float(number)) for number in range(40)]
    stream = gzip.decompress(make_block("/videos/the same video.mp4", marks, {}, {})[len(BEGIN) + 4:-len(END) - len(LENGTH) - 4])
    assert stream.count(b"/videos/the same video.mp4") == 1


def test_a_value_too_large_for_its_room_never_stops_a_sheet() -> None:
    # OR-4: whatever a profile holds, the block is written
    block = make_block("/videos/clip.mp4", [FrameMark(0, 0, 9, 9, 1e308)],
                       {"specificTimestep": 1e308, "timeOpacity": 10 ** 20, "customBGPath": "a lone half \ud800 of a pair",
                        "xTiles": -(10 ** 20)}, {})
    assert read_block(PICTURE + block) is not None


def _block_of(packed: bytes, told: int) -> bytes:
    body = struct.pack("<i", told) + packed
    return PICTURE + BEGIN + body + LENGTH + str(len(body)).encode("ascii") + END


def test_a_packed_block_that_claims_to_be_huge_is_let_go() -> None:
    # OR-4: a block that unpacks to far more than it says never eats the machine
    packed = gzip.compress(b"a" * (40 * 1024 * 1024))
    assert read_block(_block_of(packed, 40 * 1024 * 1024)) is None
    assert read_block(_block_of(packed, 2_000_000_000)) is None  # it says more than we ever read


def test_a_block_is_unpacked_no_further_than_it_says_it_is() -> None:
    # OR-4: a small block that unpacks to hundreds of millions of bytes is let go after the few it says it holds
    room = io.BytesIO()
    with gzip.GzipFile(fileobj=room, mode="wb") as packing:
        for _ in range(500):
            packing.write(bytes(1024 * 1024))  # half a thousand million bytes, packed into a few hundred thousand
    packed = room.getvalue()
    assert len(packed) < 1024 * 1024
    whole = _block_of(packed, 1024 * 1024)  # it says it holds one million bytes
    tracemalloc.start()
    try:
        assert read_block(whole) is None
        _now, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < 20 * 1024 * 1024  # not the five hundred million the packed bytes really hold


def test_a_block_with_bytes_changed_in_it_never_raises() -> None:
    # OR-4: a sheet that was damaged on a disk or in a transfer gives nothing, never an error
    whole = PICTURE + a_block()
    for place in range(len(PICTURE) + 20, len(whole) - 30, 97):
        broken = bytearray(whole)
        broken[place] = (broken[place] + 73) % 256
        read_block(bytes(broken))  # it may read or not; it may never raise


def test_a_sheet_carries_the_names_a_viewer_looks_its_classes_up_by() -> None:
    # D-028: a viewer finds its own classes by these names; a sheet that carries other names is of no use to it
    stream = gzip.decompress(a_block()[len(BEGIN) + 4:-len(END) - len(LENGTH) - 4])
    for name in (b"VideoThumbnailsMaker.Beans.VTXBean", b"VideoThumbnailsMaker.Beans.SettingsBean",
                 b"VideoThumbnailsMaker.Beans.EnvironmentBean", b"VideoThumbnailsMaker.Beans.PictureSizeVTM",
                 b"VideoThumbnailsMaker, Version=22.0.0.1, Culture=neutral, PublicKeyToken=null"):
        assert name in stream, name


def test_the_profile_is_said_in_the_blocks_own_names() -> None:
    # D-028: the fields of the block mean what the reference program's sheets show them to mean
    from chrono_thumbnails.config.profile import Profile
    from chrono_thumbnails.config.settings import ProgramSettings
    from chrono_thumbnails.engine.blockvalues import profile_values, program_values, sheet_values
    profile = Profile("x")
    profile.values.update({"timeline_flow": "row_by_row", "time_corner": "bottom_right", "intro_density": "oftener",
                           "cut_start_percent": 25.0, "cut_start_unit": "percent", "shadow_colour": "#102030"})
    values = profile_values(profile)
    assert values["timelineDirection"] == 1  # the block counts 1 for row by row (the sheets of the reference program show it)
    assert values["timePosition"] == 2  # the corners run top left, top right, bottom right, bottom left
    assert values["takeShotsFirstChoice"] == 0  # the three answers run oftener, rarer, every
    assert values["cutFirstPercents"] == 25 and values["cutFirstChoice"] == 0  # a part in %, not in seconds
    assert values["shadowContourColor"] is not None  # a colour, never an empty place
    profile.values["timeline_flow"] = "column_by_column"
    assert profile_values(profile)["timelineDirection"] == 0
    settings = ProgramSettings()
    settings.values.update({"sheet_timeout": "60"})
    profile.values["overflow"] = "several"  # Multi-Files: the profile's own since 2.0.100 (D-029)
    program = program_values(settings)
    assert program["timeLimit"] == 3  # the place in the list of times, not the seconds
    assert program["vtxExt"] is True
    assert sheet_values(profile, settings)["multiFiles"] is True  # Multi-Files is a field of the profile bean, not of the other
    # every name we fill must be a field the bean really has, or the value would quietly fall away (D-028)
    settings_fields = {name for name, _kind, _usual in SETTINGS_BEAN}
    environment_fields = {name for name, _kind, _usual in ENVIRONMENT_BEAN}
    assert set(sheet_values(profile, settings)) <= settings_fields
    assert set(program_values(settings)) <= environment_fields


def test_a_small_block_can_never_ask_for_room_the_machine_has_not() -> None:
    # OR-4: a sheet from elsewhere may say it holds thousands of millions of places; reading it gives nothing and stays small
    inner = b"".join(bytes([14]) + struct.pack("<i", 2_000_000) for _ in range(60_000))
    stream = (bytes([0]) + struct.pack("<iiii", 1, -1, 1, 0) + bytes([16]) + struct.pack("<ii", 1, 2_000_000_000)
              + inner + bytes([11]))
    body = struct.pack("<i", len(stream)) + gzip.compress(stream)
    whole = PICTURE + BEGIN + body + LENGTH + str(len(body)).encode("ascii") + END
    assert len(whole) < 100_000  # a small file
    tracemalloc.start()
    try:
        assert read_block(whole) is None
        _now, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < 200 * 1024 * 1024  # it never takes more room than a sheet of its own ever needs


def test_a_sheet_of_far_more_thumbnails_than_any_run_makes_still_reads() -> None:
    # D-028: whatever this program writes, this program reads; the caps of the reader leave room to spare
    marks = [FrameMark(number % 200 * 10, number // 200 * 10, 9, 9, float(number)) for number in range(20_000)]
    read = read_block(PICTURE + make_block("/videos/clip.mp4", marks, {}, {}))
    assert read is not None and len(read.frames) == 20_000


def test_a_row_with_more_places_than_any_sheet_has_is_refused_at_once() -> None:
    # OR-4: the refusal comes from the number the stream names, before any room is taken for it
    header = bytes([0]) + struct.pack("<iiii", 1, -1, 1, 0)
    too_many = header + bytes([16]) + struct.pack("<ii", 1, MOST_PLACES + 1) + bytes([11])
    tracemalloc.start()
    try:
        assert read_stream(too_many) is None
        _now, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < 4 * 1024 * 1024  # it never began to make that row
    # a run of empty places longer than the row itself fills the row and no more
    room = header + bytes([16]) + struct.pack("<ii", 1, 3) + bytes([14]) + struct.pack("<i", 1_000_000) + bytes([11])
    assert read_stream(room) is None  # the root is a row, not an object, so there is nothing to give back


def test_a_length_that_goes_on_and_on_is_refused_at_once() -> None:
    # OR-4: a damaged block whose length number never ends must not cost more time for every byte it holds
    header = bytes([0]) + struct.pack("<iiii", 1, -1, 1, 0)
    endless = header + bytes([6]) + struct.pack("<i", 1) + b"\xff" * 400_000 + bytes([11])
    started = time.monotonic()
    assert read_stream(endless) is None
    assert time.monotonic() - started < 1.0  # at once, not after minutes


def test_a_block_too_small_to_hold_anything_gives_nothing() -> None:
    # OR-4: a picture that ends in the markers but holds no packed block at all is read without an error
    assert read_block(PICTURE + BEGIN + b"abc" + LENGTH + b"3" + END) is None
    assert read_block(PICTURE + BEGIN + LENGTH + b"0" + END) is None
    assert read_block(PICTURE + BEGIN + b"x" + LENGTH + b"1" + END) is None


def test_a_class_with_millions_of_members_is_refused_at_once() -> None:
    # OR-4: a damaged stream may say a class has millions of members; the room for them is never taken
    header = bytes([0]) + struct.pack("<iiii", 1, -1, 1, 0)
    # with room enough for every name, so a reader that does not refuse the number would really make those lists
    huge = header + bytes([4]) + struct.pack("<i", 1) + b"\x01A" + struct.pack("<i", 4_000_000) + b"\x00" * 8_000_000
    started = time.monotonic()
    tracemalloc.start()
    try:
        assert read_stream(huge) is None
        _now, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < 4 * 1024 * 1024 and time.monotonic() - started < 1.0


def test_a_row_of_rows_with_thousands_of_ranks_is_refused_at_once() -> None:
    # OR-4: the number of places must never be worked out from a number that grew and grew first
    header = bytes([0]) + struct.pack("<iiii", 1, -1, 1, 0)
    ranks = 1_500_000
    wild = (header + bytes([7]) + struct.pack("<i", 2) + bytes([0]) + struct.pack("<i", ranks)
            + struct.pack("<i", 2) * ranks + bytes([0, 8]))
    started = time.monotonic()
    assert read_stream(wild) is None
    assert time.monotonic() - started < 1.0  # at once, not after minutes


def test_a_stream_of_countless_empty_records_is_refused() -> None:
    # OR-4: a record that holds nothing still costs room, so it counts too
    header = bytes([0]) + struct.pack("<iiii", 1, -1, 1, 0)
    empty_rows = header + b"".join(bytes([16]) + struct.pack("<ii", number + 2, 0) for number in range(1_500_000))
    tracemalloc.start()
    try:
        assert read_stream(empty_rows) is None
        _now, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < 200 * 1024 * 1024  # it stops at the cap; without it the same stream takes three times as much
