"""The work for one video: read it, work out its grid, take its frames, draw its sheet and save it next to the video. Runs in a job's
thread (engine/jobs.py); reports its progress through a callback."""
import os
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QByteArray, QFile, QFileDevice, QIODevice
from PySide6.QtGui import QImage, QImageWriter

from chrono_thumbnails.config.fields import BY_KEY
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.autogrid import AutoGridRules, GridError, automatic_grid, sheet_size
from chrono_thumbnails.core.positions import Cut, CutUnit
from chrono_thumbnails.core.simplegrid import SimpleGridRules, TileHeight, extended, simple_grid, tile_height_option
from chrono_thumbnails.core.specialgrid import PRESETS, SpecialLayout, parse_layout, special_grid
from chrono_thumbnails.core.timeline import Density, Flow, Part, TimelineRules, place_order, places_needed, substitute_positions, timeline_positions
from chrono_thumbnails.engine.grab import Frame, grab_frame, is_single_colour
from chrono_thumbnails.engine.tools import ToolError
from chrono_thumbnails.engine.jobs import Cancelled
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.ui.sheet import SheetLayout, draw_sheet, header_height, header_lines
from chrono_thumbnails.ui.sheeteffects import effects_of

# --- Version ------------------------------------------------------------
__version__ = "sheetjob.py 0.0.59"

# --- Version history ----------------------------------------------------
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

type Progress = Callable[[Path, int, int], None]  # (video, frames taken, frames in all)

LATER: dict[str, tuple[str, ...]] = {}  # the profile's values that take effect now, by key; every Matrix Type does (D-023)
LATER_PROGRAM: dict[str, tuple[str, ...]] = {"naming": ("default",)}  # the same for the Environment settings
LATER_FLAGS: tuple[str, ...] = ("own_folder_on", "one_level_up", "one_level_up_folder_on")  # another place for the sheet: a later version


def not_yet_working(profile: Profile, program: ProgramSettings) -> list[str]:
    """The choices in the profile and the Settings that take effect only in a later version; a run with any of them is not started."""
    found: list[str] = []
    for values, later in ((profile, LATER), (program, LATER_PROGRAM)):
        for key, working in later.items():
            value = values.text(key)
            if value not in working:
                text = dict(BY_KEY[key].choices).get(value, value)
                found.append(f"{BY_KEY[key].label}: \"{text}\" takes effect in a later version")
    for key in LATER_FLAGS:
        if program.flag(key):
            found.append(f"{BY_KEY[key].label}: takes effect in a later version")
    return found


def output_path(video: Path, program: ProgramSettings) -> Path:
    name = video.stem if program.flag("remove_video_extension") else video.name
    return video.with_name(f"{name}.{program.text('output_format')}")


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
    )


def video_seed(video: Path, duration_seconds: float) -> str:
    """The seed of the random choices of one video: its path and its length, so a rerun gives the same sheet (D-024)."""
    return f"{video}|{duration_seconds!r}"


def _simple_rules(profile: Profile) -> SimpleGridRules:
    """The Simple matrix's fields of the Layout window and the Non-16:9 Adjustments window (D-022)."""
    return SimpleGridRules(
        columns=profile.whole("simple_columns"),
        rows=profile.whole("simple_rows"),
        tile_width=profile.whole("simple_tile_width"),
        auto_height=profile.flag("simple_auto_height"),
        fit_screen=profile.flag("simple_fit_screen"),
        as_original=profile.flag("simple_as_original"),
        force_16_9=profile.flag("simple_force_16_9"),
        fit_screen_shape=profile.flag("simple_fit_screen_shape"),
        swap_for_vertical=profile.flag("simple_swap_for_vertical"),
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
            raise GridError(f"there is no preset {number}: the presets are 1 to {len(PRESETS)}")
        return PRESETS[number - 1]
    key = OWN_SETS[use]
    try:
        return parse_layout(profile.text(key))
    except GridError as error:
        raise GridError(f"{BY_KEY[key].label}: {error}") from error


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
        raise GridError(f"a sheet of {width} x {height} pixels is too large to make on this computer")


def _substitute(video: Path, stream_index: int, odd_rotation_clockwise: float | None, frame: Frame, positions: list[float], number: int,
                cancelled: threading.Event) -> Frame:
    """Try substituting for any color frames (D-024): the first frame a little later that is not of one colour; the frame itself
    when every try is of one colour or cannot be taken."""
    for position in substitute_positions(positions, number):
        if cancelled.is_set():
            raise Cancelled
        try:
            other = grab_frame(video, stream_index, position, frame.width, frame.height, odd_rotation_clockwise)
        except ToolError:
            continue
        if not is_single_colour(other):
            return other
    return frame


@dataclass(frozen=True)
class Sheet:
    image: QImage
    layout: SheetLayout


def make_sheet_image(video: Path, profile: Profile, cancelled: threading.Event, progress: Progress | None = None) -> Sheet:
    """The drawn sheet of one video. Raises ToolError, VideoInfoError, GridError or ValueError when it cannot be made, Cancelled when
    the run was cancelled between two frames."""
    info = probe_video(video)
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
    extend = timeline.step_seconds is not None and profile.flag("specific_step_extend")
    needed = places_needed(info.duration_seconds, info.frame_seconds, timeline) if extend else None
    effects = effects_of(profile)  # a bad value or picture fails the video before any frame is taken (D-025)
    special: SpecialLayout | None = None
    keep_shape = False  # Use it for 16:9: a frame keeps the video's shape inside its 16:9 tile, with the background around it
    if profile.text("grid_mode") == "simple":
        simple = _simple_rules(profile)
        keep_shape = profile.flag("background_for_16_9") and tile_height_option(simple) is TileHeight.FORCE_16_9
        grid = simple_grid(info.display_width, info.display_height, simple if needed is None else extended(simple, needed), rules)
    elif profile.text("grid_mode") == "special":
        special = special_layout(profile)  # Extend Matrix cannot grow a layout: the steps fill its tiles, the rest is left out
        grid = special_grid(info.display_width, info.display_height, special, rules)
    else:
        grid = automatic_grid(span if span > 0 else info.duration_seconds, info.display_width / info.display_height, rules, needed)
    layout = SheetLayout(grid, rules, lines, special)
    _check_sheet_size(layout)
    places = layout.places()
    seed = video_seed(video, info.duration_seconds)
    positions = timeline_positions(info.duration_seconds, info.frame_seconds, len(places), timeline, seed)
    order = place_order(places, Flow(profile.text("timeline_flow")), seed)
    replace_single_colour = profile.flag("replace_single_colour_frames")
    frames: list[Frame | None] = [None] * len(places)
    for number, position in enumerate(positions):
        if cancelled.is_set():
            raise Cancelled
        place = places[order[number]]
        width, height = place.width, place.height
        if keep_shape:
            width, height = fitted_size(info.display_width, info.display_height, width, height)
        frame = grab_frame(video, info.stream_index, position, width, height, info.odd_rotation_clockwise)
        if replace_single_colour and is_single_colour(frame):
            frame = _substitute(video, info.stream_index, info.odd_rotation_clockwise, frame, positions, number, cancelled)
        frames[order[number]] = frame
        if progress is not None:
            progress(video, number + 1, len(positions))
    return Sheet(draw_sheet(layout, frames, profile, effects), layout)


@dataclass(frozen=True)
class SheetResult:
    output: Path
    skipped: bool  # the sheet already existed and the Settings skip such videos


def make_sheet(video: Path, profile: Profile, program: ProgramSettings, cancelled: threading.Event, progress: Progress | None = None) -> SheetResult:
    """Makes and saves the sheet of one video: its look from the profile, its name, format and skip from the Environment and Settings
    windows. Raises as make_sheet_image does, and OSError when the sheet cannot be saved."""
    output = output_path(video, program)
    if program.flag("skip_existing") and output.exists():
        return SheetResult(output, True)
    sheet = make_sheet_image(video, profile, cancelled, progress)
    file_format = program.text("output_format")
    temporary = output.with_name(f".chrono-thumbnails-{os.getpid()}-{threading.get_ident()}.saving")  # short, whatever the video's name; normal permissions
    file = QFile(str(temporary))
    try:
        if not file.open(QIODevice.OpenModeFlag.WriteOnly):
            raise OSError(f"the sheet could not be saved in {output.parent} ({file.errorString()})")
        writer = QImageWriter(file, QByteArray(file_format.encode()))
        if file_format == "jpg":
            writer.setQuality(program.whole("jpeg_quality"))
        written = writer.write(sheet.image)
        file.close()  # closed before it is renamed: Windows cannot rename a file that is still open
        if not written:
            raise OSError(f"the sheet could not be saved in {output.parent} ({writer.errorString()})")
        if file.error() != QFileDevice.FileError.NoError:  # the last part is written at the close: a full disk shows here
            raise OSError(f"the sheet could not be saved in {output.parent} ({file.errorString()})")
        os.replace(temporary, output)
    finally:
        file.close()
        Path(temporary).unlink(missing_ok=True)
    return SheetResult(output, False)
