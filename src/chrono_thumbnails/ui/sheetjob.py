"""The work for one video: read it, work out its grid, take its frames, draw its sheets and save them where the settings say (D-026). Runs in a job's
thread (engine/jobs.py); reports its progress through a callback."""
import os
import threading
import time
from typing import override
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QByteArray, QFile, QFileDevice, QIODevice
from PySide6.QtGui import QColor, QImage, QImageReader, QImageWriter

from chrono_thumbnails.config.choices import (bars_in_background, extends, main_sheet_too, several_sheets, skip_existing,
                                              tile_height)
from chrono_thumbnails.config.fields import BY_KEY
from chrono_thumbnails.config.profile import Profile, config_folder
from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.autogrid import AutoGridRules, GridError, automatic_grid, sheet_size
from chrono_thumbnails.core.positions import Cut, CutUnit
from chrono_thumbnails.core.simplegrid import SimpleGridRules, TileHeight, extended, fewer_rows, simple_grid, tile_height_option
from chrono_thumbnails.core.specialgrid import PRESETS, SpecialLayout, parse_layout, special_grid
from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.core.webaddress import Video, video_tag
from chrono_thumbnails.core.sheetname import NamingRules, frame_base, part_stamp, stand_in_path
from chrono_thumbnails.core.timeline import (MOST_STEPS, Density, Flow, Part, TimelineRules, place_order, substitute_positions,
                                            timeline_positions)
from chrono_thumbnails.engine.grab import Frame, grab_frame, is_single_colour
from chrono_thumbnails.engine.tools import ToolError
from chrono_thumbnails.engine.jobs import Cancelled, is_held, unwatch_hold, wait_while_held, watch_hold
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.engine.sheetfiles import (SheetPlace, check_writable, copy_date, existing_sheets, make_folder, naming_rules,
                                                  release_name, sheet_place, take_name, video_source)
from chrono_thumbnails.core.sheetblock import FrameMark, make_block
from chrono_thumbnails.engine.blockvalues import program_values, sheet_values
from chrono_thumbnails.ui.sheet import (SheetLayout, draw_sheet, draw_shot, frame_marks, header_height, header_lines,
                                        stamp_band)
from chrono_thumbnails.ui.sheeteffects import effects_of
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "sheetjob.py 3.0.131"

# --- Version history ----------------------------------------------------
# v3.0.131: An own set that cannot be read names its field in the language in use; Longest time for one sheet without a silent fallback (D-034)
# v2.0.123: Its messages name the labels the Settings window shows today
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.100: The tile height, the frames that do not fit and the sheets that exist are read from their one choice; Multi-Files
#           belongs to the profile; a plan can be made from a video's details alone, for the drawing pane (D-029)
# v1.1.78: The sheet carries the video, the moments and the places of its frames behind its picture (D-028)
# v1.0.73: A video waits at its next step while the run is held, and the clock of one sheet stands still with it (D-018 item 15)
# v0.0.68: A video whose sheet takes longer than the Longest time for one sheet is stopped with a message (D-017)
# v0.0.67: Force 16:9 keeps the frame's shape with bars around it, the white border lies around the frame, and a frame file
#          is the whole tile (D-022, D-025, D-027)
# v0.0.66: The timeline of the reference program: the rows follow the steps without Extend Matrix, a specific timestep gives
#          its positions once per video, and a frame of one colour is tried once (D-024)
# v0.0.65: Multi-Files asks for Extend Matrix as well, its parts are named "_multi.0001" and carry the part stamp, the frame
#          files are named ".0000" after the sheet that was really saved, a sheet of a web address goes to the "Internet" folder
#          of the settings folder, and Skip looks only at the names (D-026, D-027)
# v0.0.63: Cancel stops a running ffprobe or ffmpeg at once; a web address with a query string gets its own sheet name; frame
#          files are named by the planned time; a skipped video gives all its sheets for Combine; a video that is cancelled or
#          fails keeps none of the sheets saved for it (D-026, D-027)
# v0.0.62: Each sheet and frame file holds the video it was made from, and Skip counts only those of this video; the folder is
#          made and checked for writing before the first frame; each sheet is saved as soon as it is drawn and a frame no later
#          sheet needs is dropped (D-026)
# v0.0.61: Save each frame capture as a separate output file, with its four options; a video by web address, saved in Your folder
#          or the folder chosen last for adding files; save_image is used for the combined picture too (D-027)
# v0.0.60: The sheet's place and name from the Settings and Environment windows: own folder, One Level Up (Folder), a folder per
#          job and per run, the naming scheme, suffix, numbers, the video's date and time; Multi-Files for the "Specific timestep"
#          with Create the Main Screenlist; nothing of these starts no run any more (D-026)
# v0.0.59: The tile effects and the background are read and checked before the first frame; with Force 16:9 and Use it for
#          16:9 a frame keeps the video's shape inside its tile (D-025)
# v0.0.58: The Advanced Timeline Control and the Timeline Flow take effect: the order of the places, the first and last frame at
#          the very start and end, the specific timestep with Extend Matrix, Randomize, the intro and outro, and frames of one
#          colour replaced by one nearby (D-024)
# v0.0.57: The Special matrix takes effect: a preset or an own set, each frame grabbed at its tile's size (D-023)
# v0.0.56: The Simple matrix takes effect: the grid comes from the Matrix Type; a sheet too large is found before the frames (D-022)
# v0.0.49: A turn that is no quarter turn reaches the frame grab (D-005)
# v0.0.38: The grid gets the profile's fewest and most rows instead of tile sizes in pixels (D-003)
# v0.0.35: The sheet's file is closed before it is renamed, so sheets are saved on Windows too
# v0.0.26: The grid gets the profile's Largest tile width instead of the fewest frames (D-003)
# v0.0.24: The grid gets the profile's Extra column from (D-003)
# v0.0.5: The name, format, skip and output folder choices come from the Environment and Settings windows (D-017)
# v0.0.4: The project is called Chrono Thumbnails
# v0.0.3: Cut first and Cut last with their own on, % and sec; another output folder starts no run yet
# v0.0.2: The temporary file has a short name, so a long video name still gets its sheet
# v0.0.1: Initial

type Progress = Callable[[Video, int, int], None]  # (video, frames taken, frames in all)

LATER: dict[str, tuple[str, ...]] = {}  # the profile's values that take effect now, by key; every Matrix Type does (D-023)
LATER_PROGRAM: dict[str, tuple[str, ...]] = {}  # the same for the Environment settings; every naming scheme does (D-026)
LATER_FLAGS: tuple[str, ...] = ()  # the Settings that start no run yet; every place of the sheet works (D-026)


def not_yet_working(profile: Profile, program: ProgramSettings) -> list[str]:
    """The choices in the profile and the Settings that take effect only in a later version; a run with any of them is not started."""
    found: list[str] = []
    for values, later in ((profile, LATER), (program, LATER_PROGRAM)):
        for key, working in later.items():
            value = values.text(key)
            if value not in working:
                text = dict(BY_KEY[key].choices).get(value, value)
                found.append(_('{field}: "{choice}" takes effect in a later version').format(field=_(BY_KEY[key].name), choice=_(text)))
    for key in LATER_FLAGS:
        if program.flag(key):
            found.append(_("{field}: takes effect in a later version").format(field=_(BY_KEY[key].name)))
    return found


def _cut(profile: Profile, prefix: str) -> Cut:
    """Cut first or Cut last: off cuts nothing; on cuts the % or the sec value, whichever is chosen."""
    if not profile.flag(f"{prefix}_on"):
        return Cut(0.0, CutUnit.SECONDS)
    if profile.text(f"{prefix}_unit") == "percent":
        return Cut(profile.number(f"{prefix}_percent"), CutUnit.PERCENT)
    return Cut(profile.number(f"{prefix}_seconds"), CutUnit.SECONDS)


def _part(profile: Profile, prefix: str) -> Part | None:
    """The intro or the outro of the Advanced Timeline Control; None when it is off (D-024)."""
    if not profile.flag(f"{prefix}_on"):
        return None
    return Part(_cut(profile, prefix), Density(profile.text(f"{prefix}_density")), profile.number(f"{prefix}_oftener"),
                profile.number(f"{prefix}_rarely"), profile.number(f"{prefix}_every_seconds"))


def timeline_rules(profile: Profile) -> TimelineRules:
    """The fields of the Advanced Timeline Control (D-024)."""
    return TimelineRules(
        cut_start=_cut(profile, "cut_start"),
        cut_end=_cut(profile, "cut_end"),
        first_at_start=profile.flag("first_frame_at_start"),
        last_at_end=profile.flag("last_frame_at_end"),
        step_seconds=profile.number("specific_step_seconds") if profile.flag("specific_step_on") else None,
        randomize_percent=profile.number("randomize_percent") if profile.flag("randomize_on") else None,
        intro=_part(profile, "intro"),
        outro=_part(profile, "outro"),
        special_matrix=profile.text("grid_mode") == "special",
        extend=extends(profile),
    )


def video_seed(video: Video, duration_seconds: float) -> str:
    """The seed of the Timeline Flow's Shuffle times: the video's path and its length, so a rerun fills the places in the same
    order; another video gets another order (D-024)."""
    return f"{video}|{duration_seconds!r}"


def _simple_rules(profile: Profile) -> SimpleGridRules:
    """The Simple matrix's fields of the Layout window and the Non-16:9 Adjustments window (D-022)."""
    return SimpleGridRules(
        columns=profile.whole("simple_columns"),
        rows=profile.whole("simple_rows"),
        tile_width=profile.whole("simple_tile_width"),
        tile_height=profile.whole("simple_tile_height"),
        auto_height=tile_height(profile) == "video_shape",  # one choice, so exactly one of these is on (D-029)
        fit_screen=tile_height(profile) == "fit_sheet",
        as_original=tile_height(profile) == "original",
        force_16_9=tile_height(profile) == "force_16_9",
        fit_screen_shape=profile.flag("simple_fit_screen_shape"),
        swap_for_vertical=profile.flag("simple_swap_for_vertical"),
        stepped=profile.flag("specific_step_on"),
    )


OWN_SETS: dict[str, str] = {"construction_set": "special_layout", "slot_1": "special_slot_1", "slot_2": "special_slot_2",
                            "slot_3": "special_slot_3"}  # the Special matrix's own sets: the value of Use, the field of its text


def special_layout(profile: Profile) -> SpecialLayout:
    """The layout the Special Matrix window's Use chooses: a preset, the Construction Set or a slot (D-023). Raises GridError, naming
    the set, when there is no such preset or the set's text cannot be read."""
    use = profile.text("special_use")
    if use not in OWN_SETS:
        number = profile.whole("special_preset")
        if not 1 <= number <= len(PRESETS):
            raise GridError(_('there is no preset {number}: the presets are 1 to {len}').format(number=number, len=len(PRESETS)))
        return PRESETS[number - 1]
    key = OWN_SETS[use]
    try:
        return parse_layout(profile.text(key))
    except GridError as error:
        raise GridError(_('{field}: {error}').format(field=_(BY_KEY[key].name), error=error)) from error


def fitted_size(video_width: int, video_height: int, tile_width: int, tile_height: int) -> tuple[int, int]:
    """The largest size of the video's shape inside the tile, at least 1 x 1 pixel and never larger than the tile (D-025)."""
    scale = min(tile_width / video_width, tile_height / video_height)
    return max(1, min(tile_width, round(video_width * scale))), max(1, min(tile_height, round(video_height * scale)))


QT_LARGEST_SIZE: int = 2**31 - 1  # Qt holds a picture's width and height in a 32-bit number


def _check_sheet_size(layout: SheetLayout) -> None:
    """A sheet this computer cannot hold fails before any frame is taken: the Simple matrix's sizes have no limit of the program's own
    (D-007), so X Tiles of a million would otherwise take a million frames first."""
    width, height = sheet_size(layout.grid, layout.rules)
    if width > QT_LARGEST_SIZE or height > QT_LARGEST_SIZE or QImage(width, height, QImage.Format.Format_RGB32).isNull():
        raise GridError(_('a sheet of {width} x {height} pixels is too large to make on this computer').format(width=width, height=height))


def _substitute(video: Video, stream_index: int, odd_rotation_clockwise: float | None, frame: Frame, positions: list[float], number: int,
                cancelled: threading.Event) -> Frame:
    """Try substituting for any color frames (D-024): the frame from the middle of the step to the next frame, as the reference
    program does; the frame itself when that one is of one colour too or cannot be taken."""
    for position in substitute_positions(positions, number):
        if cancelled.is_set():
            raise Cancelled
        try:
            other = grab_frame(video, stream_index, position, frame.width, frame.height, odd_rotation_clockwise, cancelled)
        except ToolError:
            continue
        if not is_single_colour(other):
            return other
    return frame


@dataclass(frozen=True)
class Sheet:
    image: QImage
    layout: SheetLayout
    part: int = 0  # 0 the main sheet; 1 and up a part of Multi-Files (D-026)
    shots: tuple[Frame, ...] = ()  # the sheet's frames in time order, for the frame files (D-027)
    marks: tuple[FrameMark, ...] = ()  # where every frame stands and what moment it is, for the block behind the picture (D-028)


@dataclass(frozen=True)
class PlannedSheet:
    """One sheet before its frames are taken: its grid, its frames' positions in time order, the order of its places."""

    part: int
    layout: SheetLayout
    positions: list[float]
    order: list[int]


@dataclass(frozen=True)
class SheetPlan:
    """The sheets of one video before any frame is taken (D-024, D-026)."""

    video: Video
    info: VideoInfo
    profile: Profile
    sheets: list[PlannedSheet]
    frame_border: int = 0  # the white border around each frame, in pixels; 0 when it is off
    keep_shape: bool = False  # Force 16:9: the frame keeps the video's shape inside its 16:9 tile, with bars around it

    @property
    def parts(self) -> tuple[int, ...]:
        return tuple(sheet.part for sheet in self.sheets)


def plan_sheets(video: Video, profile: Profile, cancelled: threading.Event | None = None) -> SheetPlan:
    """The sheets of one video: one, or with Multi-Files for the "Specific timestep" and steps that do not fit one sheet, a sheet
    per so many steps, and the main sheet first when Create the Main Screenlist is on (D-026 item 6). Raises ToolError,
    VideoInfoError, GridError or ValueError when they cannot be made, Cancelled when `cancelled` is set while the video is read."""
    return plan_for_info(video, probe_video(video, cancelled), profile)


def plan_for_info(video: Video, info: VideoInfo, profile: Profile) -> SheetPlan:
    """The sheets of a video whose details are known already: the plan of plan_sheets, also for the drawing pane of the Settings
    window, which plans for a video of a length and shape of the person's choosing (D-029). Raises GridError or ValueError."""
    lines = header_lines(video, info, profile)
    rules = AutoGridRules(
        sheet_max_width=profile.whole("sheet_max_width"),
        sheet_max_height=profile.whole("sheet_max_height"),
        margin=profile.whole("margin"),
        header_height=header_height(lines, profile),
        gap_width=profile.whole("gap_width"),
        gap_height=profile.whole("gap_height"),
        max_seconds_between_frames=profile.number("max_seconds_between_frames"),
        fewest_rows_square=profile.whole("fewest_rows_square"),
        most_rows_square=profile.whole("most_rows_square"),
        extra_column_percent=profile.number("extra_column_percent"),
    )
    timeline = timeline_rules(profile)
    cut_start, cut_end = timeline.cut_start, timeline.cut_end
    span = info.duration_seconds - cut_start.seconds_of(info.duration_seconds) - cut_end.seconds_of(info.duration_seconds)
    extend = extends(profile)
    # a specific timestep gives its positions before the grid is known, once, so the grid, the frames and Randomize agree (D-024)
    stepped_positions = timeline_positions(info.duration_seconds, info.frame_seconds, None, timeline) if timeline.step_seconds is not None else None
    needed = len(stepped_positions) if stepped_positions is not None else None
    if extend and needed is not None and needed >= MOST_STEPS:
        raise ValueError(_('with Frames: one every {step_seconds} seconds there are too many frames for When they do not fit: make the grid larger').format(step_seconds=timeline.step_seconds))
    effects = effects_of(profile)  # a bad value or picture fails the video before any frame is taken (D-025)
    border = effects.white_border_px  # the white border lies around the frame, so the frame is smaller than its tile (D-025)
    keep_shape = False

    def layout_of(places_for: int | None, sheet_rules: AutoGridRules | None = None) -> SheetLayout:
        nonlocal keep_shape
        sheet_rules = rules if sheet_rules is None else sheet_rules
        special: SpecialLayout | None = None
        if profile.text("grid_mode") == "simple":
            simple = _simple_rules(profile)
            # Force 16:9 never stretches the frame: it keeps its shape and bars fill the rest of the tile (D-022, D-025)
            keep_shape = tile_height_option(simple) is TileHeight.FORCE_16_9
            if places_for is not None:
                simple = extended(simple, places_for)  # Extend Matrix: rows are added until every step has a place
            elif needed is not None and not extend:
                simple = fewer_rows(simple, needed)  # a specific timestep without Extend Matrix: the rows follow the steps (D-024)

            grid = simple_grid(info.display_width, info.display_height, simple, sheet_rules)
        elif profile.text("grid_mode") == "special":
            special = special_layout(profile)  # Extend Matrix cannot grow a layout: the steps fill its tiles, the rest is left out
            grid = special_grid(info.display_width, info.display_height, special, sheet_rules)
        else:
            grid = automatic_grid(span if span > 0 else info.duration_seconds, info.display_width / info.display_height, sheet_rules, places_for)
        layout = SheetLayout(grid, sheet_rules, lines, special)
        _check_sheet_size(layout)
        return layout

    seed = video_seed(video, info.duration_seconds)
    flow = Flow(profile.text("timeline_flow"))

    def planned(part: int, layout: SheetLayout, positions: list[float]) -> PlannedSheet:
        return PlannedSheet(part, layout, positions, place_order(layout.places(), flow, seed))

    main = layout_of(needed if extend else None)
    if several_sheets(profile) and needed is not None:  # Multi-Files, the profile's own since 2.0.100 (D-026 item 6, D-029)
        # the parts keep the grid of the profile; the main sheet holds every frame. Each part keeps a line free for its stamp
        part_layout = layout_of(None, replace(rules, header_height=rules.header_height + stamp_band(profile)))
        room = len(part_layout.places())
        if needed > room:  # the steps do not fit one sheet: a sheet per `room` steps instead of a larger one
            every = stepped_positions if stepped_positions is not None else []
            sheets = [planned(index + 1, part_layout, every[start:start + room]) for index, start in enumerate(range(0, len(every), room))]
            if main_sheet_too(profile):  # the main sheet holds the same frames, so each is taken once (D-026 item 6)
                sheets.insert(0, planned(0, main, every[:len(main.places())]))
            return SheetPlan(video, info, profile, sheets, border, keep_shape)
    if stepped_positions is not None:
        positions = stepped_positions[:len(main.places())]
    else:
        positions = timeline_positions(info.duration_seconds, info.frame_seconds, len(main.places()), timeline)
    return SheetPlan(video, info, profile, [planned(0, main, positions)], border, keep_shape)


def _frame_key(plan: SheetPlan, sheet: PlannedSheet, number: int, position: float) -> tuple[float, int, int]:
    """The frame at a sheet's place `number` in time order: its time and its size; two sheets share a frame of the same key. The
    white border lies around the frame, so the frame is that much smaller than its tile (D-025)."""
    place = sheet.layout.places()[sheet.order[number]]
    border = 2 * plan.frame_border
    width, height = max(1, place.width - border), max(1, place.height - border)
    if plan.keep_shape:
        width, height = fitted_size(plan.info.display_width, plan.info.display_height, width, height)
    return position, width, height


def each_sheet(plan: SheetPlan, cancelled: threading.Event, progress: Progress | None = None) -> Iterator[Sheet]:
    """Takes the frames and draws the sheets of the plan one by one, each given as soon as it is drawn; a frame two sheets share is
    taken once, and a frame no later sheet needs is let go (only the main sheet shares frames with the parts of Multi-Files).
    Raises ToolError or ValueError when they cannot be made, Cancelled when the run was cancelled between two frames."""
    video, info, profile = plan.video, plan.info, plan.profile
    effects = effects_of(profile)
    replace_single_colour = profile.flag("replace_single_colour_frames")
    total = sum(len(sheet.positions) for sheet in plan.sheets)
    keys = [{_frame_key(plan, sheet, number, position) for number, position in enumerate(sheet.positions)} for sheet in plan.sheets]
    taken: dict[tuple[float, int, int], Frame] = {}
    done = 0
    for index, sheet in enumerate(plan.sheets):
        places = sheet.layout.places()
        frames: list[Frame | None] = [None] * len(places)  # a place without a frame stays background (D-024 item 4)
        shots: list[Frame] = []
        for number, position in enumerate(sheet.positions):
            wait_while_held(cancelled)  # Stop holds the video between frames (D-018 item 15)
            if cancelled.is_set():
                raise Cancelled
            key = _frame_key(plan, sheet, number, position)
            frame = taken.get(key)
            if frame is None:
                frame = grab_frame(video, info.stream_index, position, key[1], key[2], info.odd_rotation_clockwise, cancelled)
                if replace_single_colour and is_single_colour(frame):
                    frame = _substitute(video, info.stream_index, info.odd_rotation_clockwise, frame, sheet.positions, number, cancelled)
                taken[key] = frame
            frames[sheet.order[number]] = frame
            shots.append(frame)
            done += 1
            if progress is not None:
                progress(video, done, total)
        later = set[tuple[float, int, int]]().union(*keys[index + 1:])
        taken = {key: frame for key, frame in taken.items() if key in later}
        # Force 16:9 without Use it for 16:9: black bars fill the room the frame leaves in its tile (D-022)
        bars = QColor("#000000") if plan.keep_shape and not bars_in_background(profile) else None
        stamp = part_stamp(sheet.part, max(plan.parts))
        image = draw_sheet(sheet.layout, frames, profile, effects, stamp, bars)
        marks = frame_marks(sheet.layout, frames, profile, stamp)
        del frames
        yield Sheet(image, sheet.layout, sheet.part, tuple(shots), tuple(marks))
        del image  # the caller has saved it: it is not kept while the next sheet is drawn


def draw_sheets(plan: SheetPlan, cancelled: threading.Event, progress: Progress | None = None) -> list[Sheet]:
    """Takes the frames and draws every sheet of the plan, as each_sheet does, and keeps them all. Raises as each_sheet does."""
    return list(each_sheet(plan, cancelled, progress))


def make_sheet_image(video: Video, profile: Profile, cancelled: threading.Event, progress: Progress | None = None) -> Sheet:
    """The drawn main sheet of one video, as the preview shows it. Raises as plan_sheets and draw_sheets do."""
    return draw_sheets(plan_sheets(video, profile, cancelled=cancelled), cancelled, progress)[0]


@dataclass(frozen=True)
class SheetResult:
    output: Path  # the first sheet, or the first that already existed
    skipped: bool  # the sheets already existed and the Settings skip such videos
    outputs: tuple[Path, ...] = ()  # every sheet saved, the parts of Multi-Files too; of a skipped video every sheet that exists
    frame_files: tuple[Path, ...] = ()  # every frame file saved (D-027)
    notes: tuple[str, ...] = ()  # problems that did not stop the video, such as a date that could not be set (D-026 item 9)


SOURCE_KEY: str = "ChronoThumbnailsSource"  # the picture's text that holds the video it was made from; a key without spaces, as Qt
                                           # reads back only such keys from JPEG and PNG files (D-026 item 8)


INTERNET_FOLDER: str = "Internet"  # the folder of the settings folder that holds the sheets of videos by web address (D-027)


def internet_folder_path() -> Path:
    """The "Internet" folder of the settings folder, where the sheets of a video by web address go without Output folder (D-027)."""
    return config_folder() / INTERNET_FOLDER


def read_source(path: Path) -> str:
    """The video a saved sheet or frame file was made from, read from its text without decoding the picture; "" when it holds
    none (a sheet made before 0.0.62) or cannot be read."""
    return QImageReader(str(path)).text(SOURCE_KEY)


def save_image(image: QImage, path: Path, program: ProgramSettings, source: str = "", block: bytes = b"") -> None:
    """Writes the picture in the Picture format of the Environment window to a hidden temporary file first and then puts it in
    place; `source`, when given, is kept in the picture's text as the video it was made from, and `block`, when given, is put
    behind the finished picture, where no picture viewer reads (D-028). Raises OSError."""
    file_format = program.text("output_format")
    temporary = path.with_name(f".chrono-thumbnails-{os.getpid()}-{threading.get_ident()}.saving")  # short, whatever the video's name; normal permissions
    file = QFile(str(temporary))
    try:
        if not file.open(QIODevice.OpenModeFlag.WriteOnly):
            raise OSError(_('the sheet could not be saved in {parent} ({errorString})').format(parent=path.parent, errorString=file.errorString()))
        writer = QImageWriter(file, QByteArray(file_format.encode()))
        if file_format == "jpg":
            writer.setQuality(program.whole("jpeg_quality"))
        if source:
            writer.setText(SOURCE_KEY, source)
        written = writer.write(image)
        if written and block:
            file.seek(file.size())  # really behind the whole picture: TIFF leaves the place elsewhere (D-028)
            file.write(block)
        file.close()  # closed before it is renamed: Windows cannot rename a file that is still open
        if not written:
            raise OSError(_('the sheet could not be saved in {parent} ({errorString})').format(parent=path.parent, errorString=writer.errorString()))
        if file.error() != QFileDevice.FileError.NoError:  # the last part is written at the close: a full disk shows here
            raise OSError(_('the sheet could not be saved in {parent} ({errorString})').format(parent=path.parent, errorString=file.errorString()))
        os.replace(temporary, path)
    finally:
        file.close()
        Path(temporary).unlink(missing_ok=True)


def sheet_block(video: Video, profile: Profile, program: ProgramSettings, sheet: Sheet) -> bytes:
    """The block a sheet carries behind its picture: the video, every thumbnail's moment and place, the profile and the
    settings (D-028). The grid is the one this sheet really has, whatever the Matrix Type worked it out from. A sheet with no
    frame at all carries none."""
    if not sheet.marks:
        return b""
    grid = sheet.layout.grid
    values = sheet_values(profile, program) | {"xTiles": grid.columns, "yTiles": grid.rows,
                                        "tileWidth": grid.thumbnail_width, "tileHeight": grid.thumbnail_height}
    return make_block(video_source(video), list(sheet.marks), values, program_values(program))


def might_be_several(profile: Profile, program: ProgramSettings) -> bool:
    """Whether Multi-Files can give this video more than one sheet; only the video's length tells for sure. It asks for Use
    Specific timestep and Extend Matrix, as in the reference program (D-026 item 6)."""
    return several_sheets(profile) and profile.flag("specific_step_on")


def _save_output(image: QImage, folder: Path, base: str, rules: NamingRules, program: ProgramSettings, video: Video,
                 notes: list[str], scheme: bool = False, block: bytes = b"") -> Path:
    """One output file under a free name of the naming rules, with the video's date and time when that is on and the video is a
    file; a web address has none (D-027). The picture holds the video as its source (D-026 item 8). Raises OSError; a file whose
    date and time cannot be set is kept, and the problem is added to `notes` (D-026 item 9: a share that refuses dates still gets
    its sheets)."""
    source = video_source(video)
    path, reserved = take_name(folder, base, rules, source, read_source, scheme)
    saved = False
    try:
        save_image(image, path, program, source, block)
        saved = True
    finally:
        # whatever happened, the name is free again; a save that failed leaves no empty file behind (D-026 item 5)
        release_name(path, remove_empty=reserved and not saved)
    if program.flag("keep_original_date") and isinstance(video, Path):
        try:
            copy_date(video, path)
        except OSError as error:
            notes.append(str(error))
    return path


def frame_bases(plan: SheetPlan, place: SheetPlace, with_time: bool) -> tuple[str, ...]:
    """The names of the frame files of every sheet, in order, at the frames' planned times, counting from 0000 (D-027)."""
    return tuple(frame_base(base, index, position if with_time else None)
                 for sheet, base in zip(plan.sheets, place.bases, strict=True) for index, position in enumerate(sheet.positions))


def _save_frame_files(plan: SheetPlan, shots_of_sheets: list[tuple[Frame, ...]], sheets: list[Path], rules: NamingRules,
                      program: ProgramSettings, cancelled: threading.Event, saved: list[Path], notes: list[str]) -> None:
    """Save each frame capture as a separate output file (D-027): every frame of every sheet next to it, named after the sheet
    that was really saved and the frame's number from 0000, and its time with Add time to filename; at the tile's size, or the
    video's own with Keep original frame size; with the tile effects and the watermark when their options are on; each saved file
    is added to `saved` at once, so a failure later can remove it. Raises ToolError, OSError or Cancelled."""
    info = plan.info
    effects = effects_of(plan.profile)
    with_effects, with_watermark = program.flag("frame_files_effects"), program.flag("frame_files_watermark")
    original, with_time = program.flag("frame_files_original_size"), program.flag("frame_files_time_in_name")
    bars = QColor("#000000") if plan.keep_shape and not bars_in_background(plan.profile) else None
    for shots, path, sheet in zip(shots_of_sheets, sheets, plan.sheets, strict=True):
        for index, (shot, planned) in enumerate(zip(shots, sheet.positions, strict=True)):
            wait_while_held(cancelled)  # Stop holds the video between frames (D-018 item 15)
            if cancelled.is_set():
                raise Cancelled
            if original:
                shot = grab_frame(plan.video, info.stream_index, shot.position_seconds, info.display_width, info.display_height,
                                  info.odd_rotation_clockwise, cancelled)
            place = sheet.layout.places()[sheet.order[index]]
            # the frame file is the whole tile, as on the sheet: the white border around the frame and the bars of Force 16:9
            tile = (shot.width + 2 * plan.frame_border, shot.height + 2 * plan.frame_border) if original else (place.width, place.height)
            image = draw_shot(shot, plan.profile, effects, with_effects, with_watermark, tile, bars)
            # named by the planned time, also when a frame of one colour was replaced by a later one, so Skip finds it (D-027)
            name = frame_base(path.stem, index, planned if with_time else None)
            saved.append(_save_output(image, path.parent, name, rules, program, plan.video, notes))


class SheetDeadline(threading.Event):
    """Stops a video: set when the person cancels the run, and when the longest time for one sheet (Environment) has run out, so
    ffprobe and ffmpeg give up at once, as they do for a cancel (D-017)."""

    def __init__(self, cancelled: threading.Event) -> None:
        super().__init__()
        self._cancelled = cancelled

    def wait_while_held(self) -> None:
        """The hold of the run this video belongs to (D-018 item 15)."""
        wait_while_held(self._cancelled)

    @override
    def is_set(self) -> bool:
        return super().is_set() or self._cancelled.is_set()

    @property
    def timed_out(self) -> bool:
        """True when the time ran out, False when the person cancelled."""
        return super().is_set() and not self._cancelled.is_set()


class SheetClock:
    """The Longest time for one sheet (D-017), which does not count the time the run stands held by Stop: a video is never lost
    because the person took a while to answer the question (D-018 item 15). It is started once and stopped once."""

    def __init__(self, seconds: float, when_over: Callable[[], None], signal: threading.Event) -> None:
        self._left = seconds
        self._when_over = when_over
        self._signal = signal
        self._lock = threading.Lock()
        self._timer: threading.Timer | None = None
        self._since = 0.0
        self._done = False

    def start(self) -> None:
        watch_hold(self._signal, self._held)  # first, so no word about a hold or a go is missed
        with self._lock:  # a video that begins while the run stands held gets no clock before the run goes on again
            if not is_held(self._signal) and self._timer is None:
                self._begin()

    def stop(self) -> None:
        unwatch_hold(self._signal, self._held)
        with self._lock:
            self._done = True  # the video is over: a word about the hold that is still on its way starts no new clock
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None

    def _begin(self) -> None:
        if self._done:
            return
        self._since = time.monotonic()
        self._timer = threading.Timer(self._left, self._when_over)
        self._timer.daemon = True  # a clock never keeps the program from closing
        self._timer.start()

    def _held(self, held: bool) -> None:
        """The run was held or let go: the clock stands still while it is held, and goes on with the time it had left."""
        with self._lock:
            if held and self._timer is not None:
                self._timer.cancel()
                self._left = max(0.0, self._left - (time.monotonic() - self._since))
                self._timer = None
            elif not held and self._timer is None:
                self._begin()


def sheet_timeout_seconds(program: ProgramSettings) -> float:
    """The longest time one sheet may take, in seconds: one of the choices of Longest time for one sheet, each a whole number of
    seconds, checked where the settings were read (D-017, D-034)."""
    return float(program.text("sheet_timeout"))


def make_sheet(video: Video, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: Progress | None = None,
               run_started: datetime | None = None, internet_folder: str = "") -> SheetResult:
    """Makes and saves the sheets of one video: their look from the profile, their place, name, format and skip from the Environment
    and Settings windows (D-026), and the frame files when they are on (D-027); `run_started` tells the videos of one run apart;
    `internet_folder` is the "Internet" folder of the settings folder, where the sheets of a web address go without Output folder
    (D-027), and is taken from the settings folder itself when it is not given. Raises as
    plan_sheets and draw_sheets do, SheetNameError when a name cannot be made, and OSError when a file cannot be saved. A video
    whose sheet takes longer than the Longest time for one sheet is stopped and fails with a message (D-017)."""
    limit = sheet_timeout_seconds(program)
    if limit <= 0:
        return _make_sheet(video, profile, program, cancelled, progress, run_started, internet_folder)
    deadline = SheetDeadline(cancelled)
    clock = SheetClock(limit, deadline.set, cancelled)  # it stands still while the run is held (D-018 item 15)
    clock.start()
    try:
        return _make_sheet(video, profile, program, deadline, progress, run_started, internet_folder)
    except Cancelled:
        if deadline.timed_out:
            raise ValueError(_('the sheet took longer than the Longest time for one sheet ({text} seconds, Program), so this video was stopped').format(text=program.text('sheet_timeout'))) from None
        raise
    finally:
        clock.stop()


def _make_sheet(video: Video, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: Progress | None,
                run_started: datetime | None, internet_folder: str) -> SheetResult:
    """The work of make_sheet, with the event that stops this video already in hand."""
    rules = naming_rules(program)
    started = run_started if run_started is not None else datetime.now()
    stand_in = stand_in_path(video, rules, internet_folder or str(internet_folder_path()))
    tag = video_tag(video)
    skip = skip_existing(program)
    frame_files = program.flag("frame_files_on")
    if skip and not might_be_several(profile, program) and not frame_files:  # the place is known without reading the video
        place = sheet_place(stand_in, rules, started, tag=tag)
        found = existing_sheets(place, rules)
        if found is not None:
            return SheetResult(found[0], True, tuple(found))
    plan = plan_sheets(video, profile, cancelled)
    place = sheet_place(stand_in, rules, started, plan.parts, tag)
    if skip:
        frames = frame_bases(plan, place, program.flag("frame_files_time_in_name")) if frame_files else ()
        found = existing_sheets(SheetPlace(place.folder, place.bases + frames), rules)
        if found is not None:  # every sheet, the parts of Multi-Files too, for Combine (D-027)
            sheets = len(place.bases)
            return SheetResult(found[0], True, tuple(found[:sheets]), tuple(found[sheets:]))
    make_folder(place.folder)
    check_writable(place.folder)  # a folder that cannot be written fails before the first frame (D-026 item 7)
    saved: list[Path] = []
    notes: list[str] = []
    shots: list[Path] = []  # the frame files saved
    try:
        shots_of_sheets: list[tuple[Frame, ...]] = []  # kept only for the frame files, saved after every sheet as before
        for sheet in each_sheet(plan, cancelled, progress):  # no zip: it would hold the sheet saved last while the next is drawn
            wait_while_held(cancelled)  # Stop holds the video between sheets (D-018 item 15)
            if cancelled.is_set():  # a cancel or the longest time for one sheet: nothing of this video is kept (D-017)
                raise Cancelled
            # a sheet gets the number of the naming scheme Based on the Folder name; its frame files are named after it (D-026 item 4)
            block = sheet_block(video, plan.profile, program, sheet)
            saved.append(_save_output(sheet.image, place.folder, place.bases[len(saved)], rules, program, video, notes,
                                      scheme=True, block=block))
            if frame_files:
                shots_of_sheets.append(sheet.shots)
            del sheet  # not kept while the next sheet is drawn
        if frame_files:
            _save_frame_files(plan, shots_of_sheets, saved, rules, program, cancelled, shots, notes)
    except BaseException:
        for path in saved + shots:  # a video that is cancelled or fails keeps none of its sheets and frame files: no part of
            path.unlink(missing_ok=True)  # Multi-Files is left behind (D-026 item 8)
        raise
    return SheetResult(saved[0], False, tuple(saved), tuple(shots), tuple(dict.fromkeys(notes)))
