"""Every field of a profile and of the program (decisions D-007, D-008, D-029): its key in the file, its page and group in the Settings
window, its kind, its default, and the step from which it takes effect. The Settings window is built from this list, so a field exists
in exactly one place.
No field has a minimum or maximum of the program's own (D-007)."""
from dataclasses import dataclass, replace
from enum import Enum

from chrono_thumbnails.core.headertext import DEFAULT_TEMPLATE
from chrono_thumbnails.core.language import DEFAULT_LANGUAGE, LANGUAGES, N_, default_language
from chrono_thumbnails.core.videonames import DEFAULT_EXTENSIONS
from chrono_thumbnails.core.specialgrid import LAYOUT_HELP

# --- Version ------------------------------------------------------------
__version__ = "fields.py 3.1.158"

# --- Version history ----------------------------------------------------
# v3.1.158: The page Keyboard shortcuts, last (D-039)
# v3.1.147: UI scaling; Quarterly; no hover on Language; the language's default is the computer's (default_of) (D-037)
# v3.0.137: Name and Videos whose sheets exist on Files: the answers one under the other (the owner)
# v3.0.134: Check for updates offers Never where it offered Off; the stored value stays off (the owner)
# v3.0.132: The stored values of the choices the program decides on are named constants; corners told by value (at_top, at_right) (D-034)
# v2.0.121: Every shown word is marked for the translations (N_); the field Language, first on General (D-033)
# v2.0.118: UI Scaling on General, under Theme: a slider from 50 to 200 % (D-031)
# v2.0.120: Check for updates on General: Daily, Weekly, Monthly or Off (D-032)
# v2.0.116: The General page, first in the Settings window, holds Theme: the colour_scheme field that was Colours on Program (D-030)
# v2.0.112: "When they do not fit:" in the place of "When they do not fit the grid:", so Moments fits in 500 pixels (the owner)
# v2.0.106: The header's default font is Noto Sans Mono (the owner)
# v2.0.100: The pages, groups and words of the one Settings window; the tile height, the frames that do not fit and the sheets
#           that exist are one choice each; Multi-Files belongs to the profile (D-029)
# v1.0.76: The wording of the Advanced Timeline Control, and a name of its own for a field that carries no words (D-018 item 16)
# v1.0.75: Timeline Flow starts at Row by Row, as its label says (D-024)
# v0.0.70: Cut Corners has the six templates of the reference program instead of a radius; BMP and TIFF; four header
#          variables more (D-025, D-017, D-020)
# v0.0.68: One Level Up (Folder) and Folder name are gone; Preserve folders structure, Delete orphan Screenlists, Video
#          Extensions, the sheet timeout and Tile Height are new (D-017, D-022, D-026)
# v0.0.67: The hover texts of Fit Screen, Force 16:9, the white border and the Outside border follow the reference program
#          (D-022, D-025)
# v0.0.66: The hover texts of the timeline options follow the stepping of the reference program (D-024)
# v0.0.65: The hover texts of the output options follow the names of the reference program (D-026, D-027)
# v0.0.61: Save each frame capture as a separate output file with its four options, and Combine all files into one picture with
#          Horizontally and in pack, take effect, with hover texts (D-027)
# v0.0.60: The place and name of the sheet, the folders per job and per run, the original date and time (on by default, the
#          owner's choice) and Multi-Files with Make the main screenlist take effect, with hover texts (D-026)
# v0.0.59: The tile effects, the other effects, the background, the watermark and the two Miscellaneous options take effect,
#          with hover texts; Outline width and Corner radius are new fields (D-025)
# v0.0.58: The Advanced Timeline Control and the Timeline Flow take effect, with hover texts that say what they do (D-024)
# v0.0.57: The Special matrix takes effect: Use chooses a preset, the Construction Set or a slot; the sets are picture texts (D-023)
# v0.0.56: The Simple matrix and the Non-16:9 Adjustments take effect; the height options say their order (D-022)
# v0.0.53: Colours is the first line inside the Settings group (D-017)
# v0.0.52: Colours in the Settings window: Follow the system, Light or Dark (D-017)
# v0.0.38: Fewest rows and Most rows of a square video replace the largest and smallest tile sizes in pixels (D-003)
# v0.0.30: Layout and Gaps in a Layout window, Tile Effects and Other Effects in an Effects window (D-015)
# v0.0.26: Largest tile width replaces Fewest frames per sheet (D-003)
# v0.0.24: Extra column from (% of a tile left over), for the row-by-row grid (D-003)
# v0.0.21: Technical details became two sections: Header text, and below it the header's font, color and position (D-020)
# v0.0.20: The header is one text with variables, in Roboto Mono; its tick boxes, Stamp Details, File size and Comment are gone (D-020)
# v0.0.3: The Settings window holds the ten former Quick Settings, the Environment window the rest; both belong to the program (D-017)
# v0.0.2: The labels, groups, windows and defaults of the reference program (D-015); the options it has that were missing
# v0.0.1: Initial: every option of FEATURES.md

type FieldValue = bool | int | float | str

WORKING_STEP: int = 3  # the fields of this step and before take effect in this version


class Kind(Enum):
    BOOL = "bool"
    INT = "int"
    FLOAT = "float"
    TEXT = "text"
    CHOICE = "choice"
    COLOUR = "colour"  # "#rrggbb"
    FONT = "font"  # a font family name
    PATH = "path"  # a file on this computer


@dataclass(frozen=True)
class Field:
    key: str
    tab: str  # the page of the Settings window the field sits on (D-029)
    group: str
    label: str
    kind: Kind
    default: FieldValue
    choices: tuple[tuple[str, str], ...] = ()  # (value in the file, text in the editor)
    step: int = WORKING_STEP
    hover: str = ""
    style: str = ""  # for a choice, or an on/off field with two answers: "radio", "radio_down" or "menu", otherwise a list; for a text: "template" or "picture", otherwise one line;
    # for a whole number: "preset", otherwise a number box
    shown: bool = True  # False for the size and bold of a font: the font's "Choose font" sets them
    parts: tuple[str, ...] = ()  # for a font: the keys of its size and its bold
    program: bool = False  # True for a setting of the program, kept in settings.json and the same for every profile (D-017)
    label_after: bool = False  # the words stand after the box instead of before it, so the line reads as a sentence (D-018 item 16)
    called: str = ""  # the name a message uses for this field; its words on screen when it has none (D-018 item 16)
    after: str = ""  # words after the box: "Gaps [5] across" (D-029)

    @property
    def name(self) -> str:
        """The name a message uses for this field: its own, or the words it carries on screen."""
        return self.called or self.label

    @property
    def takes_effect(self) -> bool:
        return self.step <= WORKING_STEP


# The stored values of the choices the program decides on (D-034): written once here, in the choice lists below and in every
# comparison, so a typo is a name Python does not know instead of a branch silently taken
GRID_AUTOMATIC, GRID_SIMPLE, GRID_SPECIAL = "automatic", "simple", "special"
TILE_VIDEO_SHAPE, TILE_ORIGINAL, TILE_FIT_SHEET, TILE_FORCE_16_9, TILE_FIXED = "video_shape", "original", "fit_sheet", "force_16_9", "fixed"
OVERFLOW_LEAVE_OUT, OVERFLOW_GROW, OVERFLOW_SEVERAL, OVERFLOW_SEVERAL_AND_ALL = "leave_out", "grow", "several", "several_and_all"
FLOW_ROW_BY_ROW, FLOW_COLUMN_BY_COLUMN, FLOW_SHUFFLE = "row_by_row", "column_by_column", "shuffle"
EXISTING_MAKE_AGAIN, EXISTING_SKIP = "make_again", "skip"
NAME_OVERWRITE, NAME_NUMBER_OTHER, NAME_NUMBER_ALWAYS = "overwrite", "number_other", "number_always"
FORMAT_JPG = "jpg"
BARS_BLACK, BARS_BACKGROUND = "black", "background"  # the bars around a frame kept in 16:9
UNIT_PERCENT, UNIT_SECONDS = "percent", "seconds"
SPECIAL_PRESET, SPECIAL_CONSTRUCTION_SET = "preset", "construction_set"  # Mosaic, Use: the preset or a layout of one's own
SPECIAL_SLOT_1, SPECIAL_SLOT_2, SPECIAL_SLOT_3 = "slot_1", "slot_2", "slot_3"
DENSITY_RARELY, DENSITY_OFTENER, DENSITY_EACH = "rarely", "oftener", "each"  # the values of core.timeline.Density
CORNER_TOP_LEFT, CORNER_TOP_RIGHT = "top_left", "top_right"  # the values of core.sheetshape.Corner
CORNER_BOTTOM_RIGHT, CORNER_BOTTOM_LEFT = "bottom_right", "bottom_left"
CORNER_SIDES: dict[str, tuple[bool, bool]] = {CORNER_TOP_LEFT: (True, False), CORNER_TOP_RIGHT: (True, True),
                                              CORNER_BOTTOM_RIGHT: (False, True), CORNER_BOTTOM_LEFT: (False, False)}  # at the top, at the right


def at_top(corner: str) -> bool:
    """Whether a corner of CORNERS is at the top: told by its value, never by the words of its name (D-034)."""
    return CORNER_SIDES[corner][0]


def at_right(corner: str) -> bool:
    return CORNER_SIDES[corner][1]


SCHEME_LIGHT, SCHEME_DARK, SCHEME_SYSTEM = "light", "dark", "system"  # Theme (D-030)
ON, OFF = "on", "off"  # a yes or no shown as two radio buttons: the value of each button
CORNERS = ((CORNER_TOP_LEFT, N_("Top Left")), (CORNER_TOP_RIGHT, N_("Top Right")), (CORNER_BOTTOM_RIGHT, N_("Bottom Right")), (CORNER_BOTTOM_LEFT, N_("Bottom Left")))
CUT_UNITS = ((UNIT_PERCENT, N_("%")), (UNIT_SECONDS, N_("sec")))
CUT_LONG = ((UNIT_SECONDS, N_("seconds")), (UNIT_PERCENT, N_("%")))  # the words of a sentence: "… [1,00] (•) seconds ( ) % of the video out"
CORNER_TEMPLATES = ((CORNER_TOP_LEFT, N_("Top Left")), (CORNER_TOP_RIGHT, N_("Top Right")), (CORNER_BOTTOM_RIGHT, N_("Bottom Right")),
                    (CORNER_BOTTOM_LEFT, N_("Bottom Left")), ("tl_br", N_("TL + BR")), ("tr_bl", N_("TR + BL")))  # Cut Corners (D-025)
# the longest time one sheet may take, as the reference program offers it (D-017)
TIMEOUTS = (("15", N_("15 sec")), ("30", N_("30 sec")), ("45", N_("45 sec")), ("60", N_("1 min")), ("90", N_("1.5 min")), ("120", N_("2 min")),
            ("180", N_("3 min")), ("240", N_("4 min")), ("300", N_("5 min")), ("420", N_("7 min")), ("540", N_("9 min")), ("600", N_("10 min")),
            ("720", N_("12 min")), ("900", N_("15 min")), ("1200", N_("20 min")))
DENSITY = ((DENSITY_RARELY, N_("rarer")), (DENSITY_OFTENER, N_("denser")), (DENSITY_EACH, N_("every")))  # the value in the file never changes with a word  # "and take shots (•) rarer ( ) denser ( ) every [5]"
B, I, F, T, C, COL, FONT, P = Kind.BOOL, Kind.INT, Kind.FLOAT, Kind.TEXT, Kind.CHOICE, Kind.COLOUR, Kind.FONT, Kind.PATH
RADIO, RADIO_DOWN, MENU = "radio", "radio_down", "menu"  # a choice as radio buttons side by side or one under the other, or a "Change" button with a menu
EXTENSIONS = "extensions"  # a text of the video extensions, edited in a window of tick boxes (D-017)
TEMPLATE = "template"  # a text of several lines with the clickable variables below it (D-020)
PICTURE = "picture"  # a layout of the Mosaic: a text of several lines in a fixed-width font (D-023)
UPDATES_DAILY = "daily"  # the choices of Check for updates (D-032)
UPDATES_WEEKLY = "weekly"
UPDATES_MONTHLY = "monthly"
UPDATES_QUARTERLY = "quarterly"
UPDATES_OFF = "off"
SLIDER = "slider"  # a number on a slider with its percentage beside it: the UI scaling (D-031)
PRESET = "preset"  # the number of a preset of the Mosaic, shown with its picture (D-023)


# The pages of the Settings window (D-029): five belong to a profile, in the order a sheet is made; three are the same for every profile
LAYOUT, MOMENTS, TILES, HEADER, BACKGROUND = N_("Layout"), N_("Moments"), N_("Tiles"), N_("Header"), N_("Background")
GENERAL, FILES, EXTRA_FILES, PROGRAM = N_("General"), N_("Files"), N_("Extra files"), N_("Program")
KEYBOARD = N_("Keyboard shortcuts")  # a page without fields: its own list of keys, last (D-039, the owner, Q31)
PROFILE_PAGES: tuple[str, ...] = (LAYOUT, MOMENTS, TILES, HEADER, BACKGROUND)
SHARED_PAGES: tuple[str, ...] = (GENERAL, FILES, EXTRA_FILES, PROGRAM, KEYBOARD)  # General stands first, above Profiles; the others below (D-030)
TYPE = N_("Type")  # the group of the layout type; it shows no title (D-029)
SHEET = N_("Sheet")  # the group every layout type uses: the sheet size, the gaps and the margin (D-015)
AUTOMATIC, SIMPLE, SPECIAL = N_("Automatic"), N_("Fixed"), N_("Mosaic")  # the group of each layout type (D-015, D-029)
MATRIX_GROUPS: dict[str, str] = {GRID_AUTOMATIC: AUTOMATIC, GRID_SIMPLE: SIMPLE, GRID_SPECIAL: SPECIAL}  # the group each type shows
HEADER_TEXT, HEADER_FONT = N_("Header text"), N_("Header font")  # the two groups of the header; the second shows no title (D-020)
LOOK, TIME = N_("Look"), N_("Time on each tile")  # the two groups of Tiles, side by side (D-029)


def _mark_program(fields: list[Field]) -> list[Field]:
    """Every field of the shared pages is a setting of the program, the same for every profile (D-017, D-029)."""
    return [replace(spec, program=True) if spec.tab in SHARED_PAGES else spec for spec in fields]


def _fields() -> list[Field]:
    """Every field in the order of its page and group (D-029); the defaults are the owner's values (D-015)."""
    fr, se, oc, io = N_("Frames"), N_("Start and end"), N_("Order and choice"), N_("Intro and outro")
    bw, sb = N_("Background and watermark"), N_("Sheet border")
    wh, nm, ex, fi = N_("Where"), N_("Name"), N_("Sheets that are already there"), N_("File")
    ff, op = N_("Each frame as a picture"), N_("One picture")
    return [
        Field("grid_mode", LAYOUT, TYPE, N_("Type:"), C, GRID_AUTOMATIC,
              ((GRID_AUTOMATIC, N_("Automatic")), (GRID_SIMPLE, N_("Fixed")), (GRID_SPECIAL, N_("Mosaic"))), style=RADIO,
              hover=N_("Automatic works out the grid per video from its length and shape; Fixed uses the columns and rows below; Mosaic "
                    "uses a preset or a layout of your own. The group under the sheet size holds the settings of the type you choose"),
              called=N_("Layout type")),
        Field("sheet_max_width", LAYOUT, SHEET, N_("Sheet size, at most"), I, 1920,
              hover=N_("The largest width and height of the sheet in pixels; Automatic takes their shape as the shape to aim for"),
              called=N_("Largest sheet width")),
        Field("sheet_max_height", LAYOUT, SHEET, N_("x"), I, 1080, called=N_("Largest sheet height")),
        Field("gap_width", LAYOUT, SHEET, N_("Gaps"), I, 5, after=N_("across"), called=N_("Gap across")),
        Field("gap_height", LAYOUT, SHEET, "", I, 5, after=N_("down"), called=N_("Gap down")),
        Field("margin", LAYOUT, SHEET, N_("Margin"), I, 5, hover=N_("Around the whole sheet")),

        Field("max_seconds_between_frames", LAYOUT, AUTOMATIC, N_("Longest time between frames"), F, 60.0, after=N_("s")),
        Field("fewest_rows_square", LAYOUT, AUTOMATIC, N_("Rows for a square video:"), I, 3, called=N_("Fewest rows for a square video"),
              hover=N_("The rows of the smallest grid for a square video; other shapes get this times the square root of their shape: "
                    "3 gives 5x4 for 16:9 and 8x2 for 9:16")),
        Field("most_rows_square", LAYOUT, AUTOMATIC, N_("to"), I, 9, called=N_("Most rows for a square video"),
              hover=N_("The rows of the largest grid for a square video, the same way: 9 gives 15x12 for 16:9; a longer video gets its "
                    "frames further apart")),
        Field("extra_column_percent", LAYOUT, AUTOMATIC, N_("Add a column when a tile would stay at least"), I, 25, after=N_("% empty"),
              hover=N_("When at least this share of a tile's width would stay empty, a column more is taken and the tiles get a bit smaller")),

        Field("simple_columns", LAYOUT, SIMPLE, N_("Columns"), I, 8),
        Field("simple_rows", LAYOUT, SIMPLE, N_("Rows"), I, 7),
        Field("simple_tile_width", LAYOUT, SIMPLE, N_("Tile width"), I, 278),
        Field("tile_height", LAYOUT, SIMPLE, N_("Tile height:"), C, TILE_VIDEO_SHAPE,
              ((TILE_VIDEO_SHAPE, N_("from the video's shape")), (TILE_ORIGINAL, N_("the video's own size")), (TILE_FIT_SHEET, N_("as large as fits the sheet")),
               (TILE_FORCE_16_9, N_("16:9 with bars in")), (TILE_FIXED, N_("fixed"))), style=RADIO_DOWN,
              hover=N_("From the video's shape: the height follows the tile width. The video's own size: the tiles at the video's size, the "
                    "width too. As large as fits the sheet: the tiles as large as fits the sheet size, at the video's shape; with one "
                    "frame every so many seconds only the width is filled. 16:9: the tile is the width by 9 / 16 of it, the frame keeps "
                    "its shape inside it with bars around it. Fixed: the frame is stretched to this height"), called=N_("Tile height")),
        Field("bars_in", LAYOUT, SIMPLE, "", C, BARS_BLACK, ((BARS_BLACK, N_("black")), (BARS_BACKGROUND, N_("the background colour"))),
              called=N_("Bars in"), hover=N_("The bars around the frame: black, or the background colour of the Background page")),
        Field("simple_tile_height", LAYOUT, SIMPLE, "", I, 156, after=N_("px"), called=N_("Fixed tile height")),
        Field("simple_swap_for_vertical", LAYOUT, SIMPLE, N_("Swap width and height for vertical videos"), B, True,
              hover=N_("Tile width 400 gives 224x400 instead of 400x224 for a vertical video")),
        Field("simple_fit_screen_shape", LAYOUT, SIMPLE, N_("Fit the columns and rows to the sheet's shape"), B, False,
              hover=N_("For videos that are not 16:9: the columns x rows tiles are laid out in the columns and rows whose sheet comes "
                    "closest to the shape of the sheet size")),

        Field("special_use", LAYOUT, SPECIAL, N_("Use"), C, SPECIAL_PRESET,
              ((SPECIAL_PRESET, N_("Preset")), (SPECIAL_CONSTRUCTION_SET, N_("Construction Set")), (SPECIAL_SLOT_1, N_("Slot 1")), (SPECIAL_SLOT_2, N_("Slot 2")),
               (SPECIAL_SLOT_3, N_("Slot 3"))), style=RADIO, hover=N_("The layout of the Mosaic: the preset below, or one of your own layouts"),
              called=N_("Mosaic, use")),
        Field("special_preset", LAYOUT, SPECIAL, N_("Preset"), I, 1, style=PRESET,
              hover=N_("The presets 1 to 30; # is a small tile, a letter a larger one")),
        Field("special_layout", LAYOUT, SPECIAL, N_("Construction Set"), T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_1", LAYOUT, SPECIAL, N_("Slot 1"), T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_2", LAYOUT, SPECIAL, N_("Slot 2"), T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_3", LAYOUT, SPECIAL, N_("Slot 3"), T, "", style=PICTURE, hover=LAYOUT_HELP),

        Field("specific_step_on", MOMENTS, fr, N_("Frames:"), B, False, ((OFF, N_("spread evenly")), (ON, N_("one every"))),
              style=RADIO, called=N_("One frame every so many seconds"),
              hover=N_("Spread evenly: the grid decides how many frames, spread over the video. One every so many seconds: the first frame "
                    "at the end of Skip the first with Take the very first frame, else one step in; steps past the end of the video are "
                    "not taken, so places may stay empty")),
        Field("specific_step_seconds", MOMENTS, fr, "", F, 150.0, after=N_("seconds"), called=N_("Seconds between frames")),
        Field("overflow", MOMENTS, fr, N_("When they do not fit:"), C, OVERFLOW_LEAVE_OUT,
              ((OVERFLOW_LEAVE_OUT, N_("leave out what does not fit")), (OVERFLOW_GROW, N_("make the grid larger")), (OVERFLOW_SEVERAL, N_("several sheets")),
               (OVERFLOW_SEVERAL_AND_ALL, N_("several sheets plus one with all frames"))),
              hover=N_("Leave out: the frames that do not fit are not taken; a Fixed grid loses rows when the frames do not fill them. "
                    "Larger: Automatic picks a larger grid, Fixed adds rows; a Mosaic cannot grow, its tiles take the first frames. "
                    "Several sheets: sheets of the profile's grid (clip.mp4_multi.0001.jpg), each with its stamp [001 / 003] in a "
                    "corner; plus one with all frames: also the one sheet that holds every frame, under the plain name"),
              called=N_("When they do not fit")),
        Field("cut_start_on", MOMENTS, se, N_("Skip the first"), B, True, called=N_("Skip the first")),
        Field("cut_start_percent", MOMENTS, se, "", F, 10.0, called=N_("Skip the first, %")),
        Field("cut_start_seconds", MOMENTS, se, "", F, 1.0, called=N_("Skip the first, seconds")),
        Field("cut_start_unit", MOMENTS, se, "", C, UNIT_SECONDS, CUT_LONG, called=N_("Skip the first, the unit")),
        Field("cut_end_on", MOMENTS, se, N_("Skip the last"), B, True, called=N_("Skip the last")),
        Field("cut_end_percent", MOMENTS, se, "", F, 10.0, called=N_("Skip the last, %")),
        Field("cut_end_seconds", MOMENTS, se, "", F, 5.0, called=N_("Skip the last, seconds")),
        Field("cut_end_unit", MOMENTS, se, "", C, UNIT_SECONDS, CUT_LONG, called=N_("Skip the last, the unit")),
        Field("first_frame_at_start", MOMENTS, se, N_("Take the very first frame"), B, True,
              hover=N_("The first frame sits at the start of the video, or at the end of Skip the first when that is on; off, the first "
                    "frame sits one step in. The step itself follows from this box and Take the very last frame: with both on the part "
                    "between the skips is divided by the frames less one, with one of them by the frames, with neither by one more")),
        Field("last_frame_at_end", MOMENTS, se, N_("Take the very last frame"), B, True,
              hover=N_("The last frame sits at the end of the video, or at the start of Skip the last when that is on")),
        Field("timeline_flow", MOMENTS, oc, N_("Order:"), C, FLOW_ROW_BY_ROW,
              ((FLOW_ROW_BY_ROW, N_("row by row")), (FLOW_COLUMN_BY_COLUMN, N_("column by column")), (FLOW_SHUFFLE, N_("shuffled"))), style=RADIO,
              called=N_("Order"),
              hover=N_("The order in which the frames fill the tiles, for every layout type: column by column goes by the left edges of the "
                    "tiles, then their tops; shuffled gives the same video the same order every time")),
        Field("randomize_on", MOMENTS, oc, N_("Move each frame by chance, at most"), B, False,
              hover=N_("Each step between two frames is stretched or shortened by chance, by up to half this share of the step, so the "
                    "frames shift along the video; every run draws again"), called=N_("Move each frame by chance")),
        Field("randomize_percent", MOMENTS, oc, "", I, 10, after=N_("% of the step"), called=N_("Move each frame, %")),
        Field("replace_single_colour_frames", MOMENTS, oc, N_("Try another frame when a frame is of one colour"), B, False,
              hover=N_("A frame of one colour (black, white or any other) is replaced by the frame from the middle of the step to the next "
                    "frame; when that one is of one colour too, the frame stays")),
        Field("intro_on", MOMENTS, io, N_("Count the first"), B, False,
              hover=N_("The first part of the video gets its own step between the frames. \"rarer\" always counts, and the middle "
                    "then takes the frames the intro no longer uses; \"denser\" and \"every\" count only with one frame every so many "
                    "seconds, and for a Mosaic only when the frames that do not fit make the grid larger or more sheets")),
        Field("intro_percent", MOMENTS, io, "", F, 10.0, called=N_("Intro, %")),
        Field("intro_seconds", MOMENTS, io, "", F, 30.0, called=N_("Intro, seconds")),
        Field("intro_unit", MOMENTS, io, "", C, UNIT_SECONDS, CUT_LONG, after=N_("as intro"), called=N_("Intro, the unit")),
        Field("intro_density", MOMENTS, io, N_("and take frames"), C, DENSITY_RARELY, DENSITY, style=RADIO, called=N_("Intro, the answer")),
        Field("intro_oftener", MOMENTS, io, "", I, 5, called=N_("Intro, denser")),
        Field("intro_rarely", MOMENTS, io, "", I, 5, called=N_("Intro, rarer")),
        Field("intro_every_seconds", MOMENTS, io, "", F, 10.0, called=N_("Intro, every")),
        Field("outro_on", MOMENTS, io, N_("Count the last"), B, False,
              hover=N_("The last part of the video gets its own step between the frames, from the frame whose next one would fall in it. "
                    "\"rarer\" always counts, and the middle then takes the frames the outro no longer uses; \"denser\" and \"every\" "
                    "count only with one frame every so many seconds, and for a Mosaic only when the frames that do not fit make the "
                    "grid larger or more sheets")),
        Field("outro_percent", MOMENTS, io, "", F, 10.0, called=N_("Outro, %")),
        Field("outro_seconds", MOMENTS, io, "", F, 30.0, called=N_("Outro, seconds")),
        Field("outro_unit", MOMENTS, io, "", C, UNIT_SECONDS, CUT_LONG, after=N_("as outro"), called=N_("Outro, the unit")),
        Field("outro_density", MOMENTS, io, N_("and take frames"), C, DENSITY_RARELY, DENSITY, style=RADIO, called=N_("Outro, the answer")),
        Field("outro_oftener", MOMENTS, io, "", I, 5, called=N_("Outro, denser")),
        Field("outro_rarely", MOMENTS, io, "", I, 5, called=N_("Outro, rarer")),
        Field("outro_every_seconds", MOMENTS, io, "", F, 10.0, called=N_("Outro, every")),

        Field("white_border_on", TILES, LOOK, N_("White border"), B, False,
              hover=N_("A white band of this many pixels around the frame of each tile: the frame is that much smaller than its tile")),
        Field("white_border_px", TILES, LOOK, "", I, 5, after=N_("px"), called=N_("White border width")),
        Field("outline_on", TILES, LOOK, N_("Outline"), B, True,
              hover=N_("A line of the outline width in pixels at the very edge of each tile, inside the tile")),
        Field("outline_colour", TILES, LOOK, N_("Colour"), COL, "#000000", called=N_("Outline colour")),
        Field("outline_px", TILES, LOOK, N_("Width"), I, 1, called=N_("Outline width")),
        Field("shadow_on", TILES, LOOK, N_("Drop shadow"), B, False,
              hover=N_("The tile's shape in the shadow colour behind each tile, moved the offset in pixels to the bottom right")),
        Field("shadow_colour", TILES, LOOK, N_("Colour"), COL, "#000000", called=N_("Shadow colour")),
        Field("shadow_contour", TILES, LOOK, N_("All around"), B, False,
              hover=N_("The shadow lies around the whole tile, the offset wide on every side, instead of to the bottom right")),
        Field("shadow_opacity", TILES, LOOK, N_("Opacity"), I, 100, called=N_("Shadow opacity"), hover=N_("0 is invisible, 100 is solid")),
        Field("shadow_offset", TILES, LOOK, N_("Offset"), I, 3, called=N_("Shadow offset")),
        Field("cut_corners", TILES, LOOK, N_("Cut corners"), B, False,
              hover=N_("A corner of each tile is cut off straight, like the folded corner of a page, as big as a fifth of the tile's "
                    "height; the background shows in the cut")),
        Field("cut_corners_template", TILES, LOOK, "", C, CORNER_TOP_LEFT, CORNER_TEMPLATES, style=MENU, called=N_("Which corners"),
              hover=N_("Which corners are cut: one of the four, or two opposite ones")),
        Field("greyscale", TILES, LOOK, N_("Grey scale"), B, False, hover=N_("The frames in grey; the time keeps its colour")),

        Field("time_on", TILES, TIME, N_("Show the time (00:00:00)"), B, True),
        Field("time_font", TILES, TIME, N_("Choose font"), FONT, "Arial", parts=("time_font_size", "time_bold"),
              hover=N_("The largest font size; a wider time gets a smaller font"), called=N_("Time font")),
        Field("time_font_size", TILES, TIME, N_("Font size"), I, 14, shown=False, called=N_("Time font size")),
        Field("time_bold", TILES, TIME, N_("Bold"), B, False, shown=False, called=N_("Time bold")),
        Field("time_colour", TILES, TIME, N_("Colour"), COL, "#ffffff", called=N_("Time colour")),
        Field("time_corner", TILES, TIME, N_("Corner"), C, CORNER_BOTTOM_RIGHT, CORNERS, style=MENU, called=N_("Time corner")),
        Field("time_contour_on", TILES, TIME, N_("Contour"), B, True),
        Field("time_contour_colour", TILES, TIME, N_("Colour"), COL, "#000000", called=N_("Contour colour")),
        Field("time_contour", TILES, TIME, N_("Width"), C, "contour_1",
              (("contour_1", N_("Contour 1")), ("contour_2", N_("Contour 2")), ("contour_3", N_("Contour 3"))), style=MENU, called=N_("Contour width")),
        Field("time_opacity", TILES, TIME, N_("Opacity"), I, 100, called=N_("Time opacity")),
        Field("time_max_width_percent", TILES, TIME, N_("Widest share of the tile"), I, 50, after=N_("%"),
              hover=N_("A wider time gets a smaller font")),

        Field("header_template", HEADER, HEADER_TEXT, N_("Header text"), T, DEFAULT_TEMPLATE, style=TEMPLATE,
              hover=N_("Each line is a line of the header; a click on a variable in the list puts it where the cursor is. Empty: no header")),
        Field("header_font", HEADER, HEADER_FONT, N_("Choose font"), FONT, "Noto Sans Mono", parts=("header_font_size", "header_bold"),
              called=N_("Header font")),
        Field("header_font_size", HEADER, HEADER_FONT, N_("Font size"), I, 20, shown=False, called=N_("Header font size")),
        Field("header_bold", HEADER, HEADER_FONT, N_("Bold"), B, True, shown=False, called=N_("Header bold")),
        Field("header_colour", HEADER, HEADER_FONT, N_("Colour"), COL, "#ffffff", called=N_("Header colour")),
        Field("header_position", HEADER, HEADER_FONT, N_("Position"), C, CORNER_TOP_LEFT, CORNERS, style=MENU, called=N_("Header position")),
        Field("thousands_with_spaces", HEADER, HEADER_FONT, N_("Separate thousands by spaces (2 324 MB)"), B, True,
              hover=N_("The file size in the header in bytes, MB and GB")),

        Field("background_colour", BACKGROUND, bw, N_("Background colour"), COL, "#000000"),
        Field("background_image_on", BACKGROUND, bw, N_("Your background"), B, False,
              hover=N_("The picture behind the tiles and the header, centred: a larger picture is scaled down to cover the sheet, a smaller "
                    "one keeps its size unless Zoom in pictures smaller than their room is on")),
        Field("background_image", BACKGROUND, bw, "", P, "", called=N_("Background picture")),
        Field("watermark_on", BACKGROUND, bw, N_("Watermark"), B, False,
              hover=N_("The picture over the whole sheet in the chosen corner, inside the margin: a larger picture is scaled down to fit, a "
                    "smaller one keeps its size unless Zoom in pictures smaller than their room is on")),
        Field("watermark_image", BACKGROUND, bw, "", P, "", called=N_("Watermark picture")),
        Field("watermark_transparent_colour", BACKGROUND, bw, N_("Transparent colour"), COL, "#ffffff",
              hover=N_("Pixels of exactly this colour become transparent; the picture's own transparency is kept too")),
        Field("watermark_opacity", BACKGROUND, bw, N_("Opacity"), I, 20, called=N_("Watermark opacity"), hover=N_("0 is invisible, 100 is solid")),
        Field("watermark_position", BACKGROUND, bw, N_("Corner"), C, CORNER_BOTTOM_RIGHT, CORNERS, style=MENU, called=N_("Watermark corner")),
        Field("zoom_small_pictures", BACKGROUND, bw, N_("Zoom in pictures smaller than their room"), B, False,
              hover=N_("Your background and the watermark: a picture smaller than its room is scaled up to fill it")),
        Field("outside_border_on", BACKGROUND, sb, N_("A line around the whole sheet"), B, False,
              hover=N_("A line of one pixel in this colour around the whole sheet, at its very edge")),
        Field("outside_border_colour", BACKGROUND, sb, N_("Colour"), COL, "#ffffff", called=N_("Sheet border colour")),

        Field("own_folder_on", FILES, wh, N_("Save sheets:"), B, False, ((OFF, N_("next to each video")), (ON, N_("in this folder"))),
              style=RADIO_DOWN, called=N_("Save sheets in this folder"),
              hover=N_("Next to each video, or every sheet in one folder; the folder is made when it is missing")),
        Field("own_folder", FILES, wh, "", P, "", called=N_("The folder for the sheets")),
        Field("preserve_folders", FILES, wh, N_("Keep the folder structure"), B, False,
              hover=N_("The video's own folders are made again inside the folder, from the disk or share the video sits on, so videos of "
                    "the same name from different folders keep their sheets apart")),
        Field("delete_orphans", FILES, wh, N_("Delete sheets whose video is gone"), B, False,
              hover=N_("At Start every picture in the folder whose video has gone is deleted; a picture is kept while its video's folder "
                    "cannot be reached, and one that holds no video is never touched")),
        Field("folder_per_job", FILES, wh, N_("A folder for each video"), B, False,
              hover=N_("Each video's sheets go to a folder of their own, named after the sheet (clip.mp4); when a file of that name is "
                    "there already, after the video without its extension, and otherwise clip.mp4_folder")),
        Field("folder_per_run", FILES, wh, N_("A new folder for each run"), B, False,
              hover=N_("Each Start puts its sheets in a new folder Run_000001, counting up from the numbers already in that folder")),
        Field("naming", FILES, nm, N_("Name:"), C, "default",
              (("default", N_("the video's name")), ("folder_name", N_("the folder's name with a number")), ("folder_and_file", N_("both"))), style=RADIO_DOWN,
              hover=N_("The video's name: clip.mp4.jpg; the folder's name with a number: the name of the video's folder with a number per "
                    "sheet in that folder (Holiday_0001.jpg); both: Holiday_clip.mp4.jpg"), called=N_("Name")),
        Field("remove_video_extension", FILES, nm, N_("Remove the video extension"), B, False),
        Field("custom_suffix_on", FILES, nm, N_("Add a suffix"), B, False,
              hover=N_("The text is added to the name just before the extension, exactly as typed (clip.mp4_sheet.jpg)")),
        Field("custom_suffix", FILES, nm, "", T, "", called=N_("Suffix")),
        Field("existing_sheets", FILES, ex, N_("Videos whose sheets exist:"), C, EXISTING_MAKE_AGAIN, ((EXISTING_MAKE_AGAIN, N_("make them again")), (EXISTING_SKIP, N_("skip them"))),
              style=RADIO_DOWN, hover=N_("Skip them: a video is skipped when every file it would make is there already; only the names are "
                                 "looked at, not what is in the files"), called=N_("Videos whose sheets exist")),
        Field("name_taken", FILES, ex, N_("When the name is taken:"), C, NAME_OVERWRITE,
              ((NAME_OVERWRITE, N_("write over it")), (NAME_NUMBER_OTHER, N_("add a number if it is another video's sheet")),
               (NAME_NUMBER_ALWAYS, N_("always add a number"))), style=RADIO_DOWN,
              hover=N_("Write over it: the file is replaced. Another video's sheet: the first free number is added (clip.mp4_(COPY_0001).jpg), "
                    "a sheet of this video itself is made again. Always: a sheet never replaces a file, the next run gets the next number"),
              called=N_("When the name is taken")),
        Field("output_format", FILES, fi, N_("File type"), C, FORMAT_JPG,
              ((FORMAT_JPG, N_("JPG")), ("bmp", N_("BMP")), ("png", N_("PNG")), ("tiff", N_("TIFF"))),
              hover=N_("The file type of the sheets, the frame files and the combined picture; BMP and TIFF files are many times "
                    "larger than JPG")),
        Field("jpeg_quality", FILES, fi, N_("Quality"), I, 90, called=N_("JPEG quality")),
        Field("keep_original_date", FILES, fi, N_("Give the files the video's date and time"), B, True,
              hover=N_("The sheet gets the date and time of the video's last change")),

        Field("frame_files_on", EXTRA_FILES, ff, N_("Also save each frame as a picture"), B, False,
              hover=N_("Each frame of a sheet is also saved as a picture of its own next to the sheet, named after it with the frame's "
                    "number from 0000: clip.mp4.0002.jpg")),
        Field("frame_files_effects", EXTRA_FILES, ff, N_("With the tile effects"), B, False,
              hover=N_("Each frame file gets the tile effects and the time of the profile, as its tile on the sheet; the shadow lies "
                    "outside the tile and is left out")),
        Field("frame_files_watermark", EXTRA_FILES, ff, N_("With the watermark"), B, False,
              hover=N_("Each frame file gets the profile's watermark, when it is on, in its corner")),
        Field("frame_files_original_size", EXTRA_FILES, ff, N_("At the video's own size"), B, False,
              hover=N_("Each frame file at the video's own size instead of the size of its tile")),
        Field("frame_files_time_in_name", EXTRA_FILES, ff, N_("The time in the name"), B, False,
              hover=N_("The frame's time is added to the name of each frame file: clip.mp4.0002 - 00-01-05.jpg")),
        Field("combine_on", EXTRA_FILES, op, N_("Also put all sheets of a run in one picture"), B, False,
              hover=N_("After a run, the sheets it made are put in one picture, named after the folder the first video is in "
                    "(_Holiday.all.jpg), in the folder of the first sheet")),
        Field("combine_horizontally", EXTRA_FILES, op, N_("Side by side"), B, False,
              hover=N_("The sheets side by side in one row; otherwise one under the other")),
        Field("combine_pack", EXTRA_FILES, op, N_("Sheets per picture"), T, "All",
              hover=N_("All: every sheet of the run in one picture; a number: a picture per so many sheets, numbered "
                    "(_Holiday.all_pack.0001.jpg)")),

        Field("language", GENERAL, N_("Language"), "", C, DEFAULT_LANGUAGE, choices=LANGUAGES, called=N_("Language"),  # first on General (D-033)
              ),  # no hover: Language is one dropdown under its heading, nothing more (APPLICATION-REQUIREMENTS 8.5 #8, D-037)
        Field("colour_scheme", GENERAL, N_("Theme"), "", C, SCHEME_SYSTEM,  # the key and values of Colours, so every choice made stays (D-030)
              choices=((SCHEME_LIGHT, N_("Light")), (SCHEME_DARK, N_("Dark")), (SCHEME_SYSTEM, N_("Follow the system"))), style=RADIO_DOWN, called=N_("Theme"),
              hover=N_("Light or dark windows; Follow the system switches along with the system")),
        Field("ui_scale", GENERAL, N_("UI scaling"), "", I, 100, style=SLIDER, called=N_("UI scaling"),  # 50 to 200 %, steps of 5 (D-031)
              hover=N_("How large every window of the program is drawn: its text, buttons, boxes and spacing")),
        Field("update_check", GENERAL, N_("Check for updates"), "", C, UPDATES_DAILY,  # Check now beside it (D-032)
              choices=((UPDATES_DAILY, N_("Daily")), (UPDATES_WEEKLY, N_("Weekly")), (UPDATES_MONTHLY, N_("Monthly")), (UPDATES_QUARTERLY, N_("Quarterly")),
                       (UPDATES_OFF, N_("Never"))),
              called=N_("Check for updates"), hover=N_("How often the program asks GitHub for a newer version; Check Now asks at once")),
        Field("video_extensions", PROGRAM, N_("Videos"), N_("Video Extensions"), T, DEFAULT_EXTENSIONS, style=EXTENSIONS,
              hover=N_("The extensions a file must have to count as a video, for Add Folders, Add Files and a drop on the window; "
                    "the button opens the list to tick them")),
        Field("sheet_timeout", PROGRAM, N_("Timeouts"), N_("Longest time for one sheet"), C, "180", TIMEOUTS,
              hover=N_("A video whose sheet takes longer than this is stopped and fails with a message; the run goes on with the next "
                    "video. One call to ffprobe or ffmpeg keeps its own limit of 60 seconds")),
    ]


FIELDS: tuple[Field, ...] = tuple(_mark_program(_fields()))
LANGUAGE_KEY = "language"


def default_of(spec: Field) -> FieldValue:
    """A field's default; the language's is the computer's language when the program has it, chosen at the start (APPLICATION-
    REQUIREMENTS 8.1.8, D-037)."""
    return default_language() if spec.key == LANGUAGE_KEY else spec.default
BY_KEY: dict[str, Field] = {field.key: field for field in FIELDS}
TABS: tuple[str, ...] = (GENERAL, *PROFILE_PAGES, *SHARED_PAGES[1:])  # the pages, in the order of the Settings window (D-029, D-030)
PROFILE_FIELDS: tuple[Field, ...] = tuple(field for field in FIELDS if not field.program)
PROGRAM_FIELDS: tuple[Field, ...] = tuple(field for field in FIELDS if field.program)
