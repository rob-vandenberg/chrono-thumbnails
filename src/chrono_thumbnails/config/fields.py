"""Every field of a profile and of the program (decisions D-007, D-008, D-029): its key in the file, its page and group in the Settings
window, its kind, its default, and the step from which it takes effect. The Settings window is built from this list, so a field exists
in exactly one place.
No field has a minimum or maximum of the program's own (D-007)."""
from dataclasses import dataclass, replace
from enum import Enum

from chrono_thumbnails.core.headertext import DEFAULT_TEMPLATE
from chrono_thumbnails.core.videonames import DEFAULT_EXTENSIONS
from chrono_thumbnails.core.specialgrid import LAYOUT_HELP, PRESETS

# --- Version ------------------------------------------------------------
__version__ = "fields.py 2.0.120"

# --- Version history ----------------------------------------------------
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


CORNERS = (("top_left", "Top Left"), ("top_right", "Top Right"), ("bottom_right", "Bottom Right"), ("bottom_left", "Bottom Left"))
CUT_UNITS = (("percent", "%"), ("seconds", "sec"))
CUT_LONG = (("seconds", "seconds"), ("percent", "%"))  # the words of a sentence: "… [1,00] (•) seconds ( ) % of the video out"
CORNER_TEMPLATES = (("top_left", "Top Left"), ("top_right", "Top Right"), ("bottom_right", "Bottom Right"),
                    ("bottom_left", "Bottom Left"), ("tl_br", "TL + BR"), ("tr_bl", "TR + BL"))  # Cut Corners (D-025)
# the longest time one sheet may take, as the reference program offers it (D-017)
TIMEOUTS = (("15", "15 sec"), ("30", "30 sec"), ("45", "45 sec"), ("60", "1 min"), ("90", "1.5 min"), ("120", "2 min"),
            ("180", "3 min"), ("240", "4 min"), ("300", "5 min"), ("420", "7 min"), ("540", "9 min"), ("600", "10 min"),
            ("720", "12 min"), ("900", "15 min"), ("1200", "20 min"))
DENSITY = (("rarely", "rarer"), ("oftener", "denser"), ("each", "every"))  # the value in the file never changes with a word  # "and take shots (•) rarer ( ) denser ( ) every [5]"
B, I, F, T, C, COL, FONT, P = Kind.BOOL, Kind.INT, Kind.FLOAT, Kind.TEXT, Kind.CHOICE, Kind.COLOUR, Kind.FONT, Kind.PATH
RADIO, RADIO_DOWN, MENU = "radio", "radio_down", "menu"  # a choice as radio buttons side by side or one under the other, or a "Change" button with a menu
EXTENSIONS = "extensions"  # a text of the video extensions, edited in a window of tick boxes (D-017)
TEMPLATE = "template"  # a text of several lines with the clickable variables below it (D-020)
PICTURE = "picture"  # a layout of the Mosaic: a text of several lines in a fixed-width font (D-023)
UPDATES_DAILY = "daily"  # the choices of Check for updates (D-032)
UPDATES_WEEKLY = "weekly"
UPDATES_MONTHLY = "monthly"
UPDATES_OFF = "off"
SLIDER = "slider"  # a number on a slider with its percentage beside it: the UI scaling (D-031)
PRESET = "preset"  # the number of a preset of the Mosaic, shown with its picture (D-023)


# The pages of the Settings window (D-029): five belong to a profile, in the order a sheet is made; three are the same for every profile
LAYOUT, MOMENTS, TILES, HEADER, BACKGROUND = "Layout", "Moments", "Tiles", "Header", "Background"
GENERAL, FILES, EXTRA_FILES, PROGRAM = "General", "Files", "Extra files", "Program"
PROFILE_PAGES: tuple[str, ...] = (LAYOUT, MOMENTS, TILES, HEADER, BACKGROUND)
SHARED_PAGES: tuple[str, ...] = (GENERAL, FILES, EXTRA_FILES, PROGRAM)  # General stands first, above Profiles; the others below (D-030)
TYPE = "Type"  # the group of the layout type; it shows no title (D-029)
SHEET = "Sheet"  # the group every layout type uses: the sheet size, the gaps and the margin (D-015)
AUTOMATIC, SIMPLE, SPECIAL = "Automatic", "Fixed", "Mosaic"  # the group of each layout type (D-015, D-029)
MATRIX_GROUPS: dict[str, str] = {"automatic": AUTOMATIC, "simple": SIMPLE, "special": SPECIAL}  # the group each type shows
HEADER_TEXT, HEADER_FONT = "Header text", "Header font"  # the two groups of the header; the second shows no title (D-020)
LOOK, TIME = "Look", "Time on each tile"  # the two groups of Tiles, side by side (D-029)


def _mark_program(fields: list[Field]) -> list[Field]:
    """Every field of the shared pages is a setting of the program, the same for every profile (D-017, D-029)."""
    return [replace(spec, program=True) if spec.tab in SHARED_PAGES else spec for spec in fields]


def _fields() -> list[Field]:
    """Every field in the order of its page and group (D-029); the defaults are the owner's values (D-015)."""
    fr, se, oc, io = "Frames", "Start and end", "Order and choice", "Intro and outro"
    bw, sb = "Background and watermark", "Sheet border"
    wh, nm, ex, fi = "Where", "Name", "Sheets that are already there", "File"
    ff, op = "Each frame as a picture", "One picture"
    return [
        Field("grid_mode", LAYOUT, TYPE, "Type:", C, "automatic",
              (("automatic", "Automatic"), ("simple", "Fixed"), ("special", "Mosaic")), style=RADIO,
              hover="Automatic works out the grid per video from its length and shape; Fixed uses the columns and rows below; Mosaic "
                    "uses a preset or a layout of your own. The group under the sheet size holds the settings of the type you choose",
              called="Layout type"),
        Field("sheet_max_width", LAYOUT, SHEET, "Sheet size, at most", I, 1920,
              hover="The largest width and height of the sheet in pixels; Automatic takes their shape as the shape to aim for",
              called="Largest sheet width"),
        Field("sheet_max_height", LAYOUT, SHEET, "x", I, 1080, called="Largest sheet height"),
        Field("gap_width", LAYOUT, SHEET, "Gaps", I, 5, after="across", called="Gap across"),
        Field("gap_height", LAYOUT, SHEET, "", I, 5, after="down", called="Gap down"),
        Field("margin", LAYOUT, SHEET, "Margin", I, 5, hover="Around the whole sheet"),

        Field("max_seconds_between_frames", LAYOUT, AUTOMATIC, "Longest time between frames", F, 60.0, after="s"),
        Field("fewest_rows_square", LAYOUT, AUTOMATIC, "Rows for a square video:", I, 3, called="Fewest rows for a square video",
              hover="The rows of the smallest grid for a square video; other shapes get this times the square root of their shape: "
                    "3 gives 5x4 for 16:9 and 8x2 for 9:16"),
        Field("most_rows_square", LAYOUT, AUTOMATIC, "to", I, 9, called="Most rows for a square video",
              hover="The rows of the largest grid for a square video, the same way: 9 gives 15x12 for 16:9; a longer video gets its "
                    "frames further apart"),
        Field("extra_column_percent", LAYOUT, AUTOMATIC, "Add a column when a tile would stay at least", I, 25, after="% empty",
              hover="When at least this share of a tile's width would stay empty, a column more is taken and the tiles get a bit smaller"),

        Field("simple_columns", LAYOUT, SIMPLE, "Columns", I, 8),
        Field("simple_rows", LAYOUT, SIMPLE, "Rows", I, 7),
        Field("simple_tile_width", LAYOUT, SIMPLE, "Tile width", I, 278),
        Field("tile_height", LAYOUT, SIMPLE, "Tile height:", C, "video_shape",
              (("video_shape", "from the video's shape"), ("original", "the video's own size"), ("fit_sheet", "as large as fits the sheet"),
               ("force_16_9", "16:9 with bars in"), ("fixed", "fixed")), style=RADIO_DOWN,
              hover="From the video's shape: the height follows the tile width. The video's own size: the tiles at the video's size, the "
                    "width too. As large as fits the sheet: the tiles as large as fits the sheet size, at the video's shape; with one "
                    "frame every so many seconds only the width is filled. 16:9: the tile is the width by 9 / 16 of it, the frame keeps "
                    "its shape inside it with bars around it. Fixed: the frame is stretched to this height", called="Tile height"),
        Field("bars_in", LAYOUT, SIMPLE, "", C, "black", (("black", "black"), ("background", "the background colour")),
              called="Bars in", hover="The bars around the frame: black, or the background colour of the Background page"),
        Field("simple_tile_height", LAYOUT, SIMPLE, "", I, 156, after="px", called="Fixed tile height"),
        Field("simple_swap_for_vertical", LAYOUT, SIMPLE, "Swap width and height for vertical videos", B, True,
              hover="Tile width 400 gives 224x400 instead of 400x224 for a vertical video"),
        Field("simple_fit_screen_shape", LAYOUT, SIMPLE, "Fit the columns and rows to the sheet's shape", B, False,
              hover="For videos that are not 16:9: the columns x rows tiles are laid out in the columns and rows whose sheet comes "
                    "closest to the shape of the sheet size"),

        Field("special_use", LAYOUT, SPECIAL, "Use", C, "preset",
              (("preset", "Preset"), ("construction_set", "Construction Set"), ("slot_1", "Slot 1"), ("slot_2", "Slot 2"),
               ("slot_3", "Slot 3")), style=RADIO, hover="The layout of the Mosaic: the preset below, or one of your own layouts",
              called="Mosaic, use"),
        Field("special_preset", LAYOUT, SPECIAL, "Preset", I, 1, style=PRESET,
              hover=f"The presets 1 to {len(PRESETS)}; # is a small tile, a letter a larger one"),
        Field("special_layout", LAYOUT, SPECIAL, "Construction Set", T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_1", LAYOUT, SPECIAL, "Slot 1", T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_2", LAYOUT, SPECIAL, "Slot 2", T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_3", LAYOUT, SPECIAL, "Slot 3", T, "", style=PICTURE, hover=LAYOUT_HELP),

        Field("specific_step_on", MOMENTS, fr, "Frames:", B, False, (("off", "spread evenly"), ("on", "one every")),
              style=RADIO, called="One frame every so many seconds",
              hover="Spread evenly: the grid decides how many frames, spread over the video. One every so many seconds: the first frame "
                    "at the end of Skip the first with Take the very first frame, else one step in; steps past the end of the video are "
                    "not taken, so places may stay empty"),
        Field("specific_step_seconds", MOMENTS, fr, "", F, 150.0, after="seconds", called="Seconds between frames"),
        Field("overflow", MOMENTS, fr, "When they do not fit:", C, "leave_out",
              (("leave_out", "leave out what does not fit"), ("grow", "make the grid larger"), ("several", "several sheets"),
               ("several_and_all", "several sheets plus one with all frames")),
              hover="Leave out: the frames that do not fit are not taken; a Fixed grid loses rows when the frames do not fill them. "
                    "Larger: Automatic picks a larger grid, Fixed adds rows; a Mosaic cannot grow, its tiles take the first frames. "
                    "Several sheets: sheets of the profile's grid (clip.mp4_multi.0001.jpg), each with its stamp [001 / 003] in a "
                    "corner; plus one with all frames: also the one sheet that holds every frame, under the plain name",
              called="When they do not fit"),
        Field("cut_start_on", MOMENTS, se, "Skip the first", B, True, called="Skip the first"),
        Field("cut_start_percent", MOMENTS, se, "", F, 10.0, called="Skip the first, %"),
        Field("cut_start_seconds", MOMENTS, se, "", F, 1.0, called="Skip the first, seconds"),
        Field("cut_start_unit", MOMENTS, se, "", C, "seconds", CUT_LONG, called="Skip the first, the unit"),
        Field("cut_end_on", MOMENTS, se, "Skip the last", B, True, called="Skip the last"),
        Field("cut_end_percent", MOMENTS, se, "", F, 10.0, called="Skip the last, %"),
        Field("cut_end_seconds", MOMENTS, se, "", F, 5.0, called="Skip the last, seconds"),
        Field("cut_end_unit", MOMENTS, se, "", C, "seconds", CUT_LONG, called="Skip the last, the unit"),
        Field("first_frame_at_start", MOMENTS, se, "Take the very first frame", B, True,
              hover="The first frame sits at the start of the video, or at the end of Skip the first when that is on; off, the first "
                    "frame sits one step in. The step itself follows from this box and Take the very last frame: with both on the part "
                    "between the skips is divided by the frames less one, with one of them by the frames, with neither by one more"),
        Field("last_frame_at_end", MOMENTS, se, "Take the very last frame", B, True,
              hover="The last frame sits at the end of the video, or at the start of Skip the last when that is on"),
        Field("timeline_flow", MOMENTS, oc, "Order:", C, "row_by_row",
              (("row_by_row", "row by row"), ("column_by_column", "column by column"), ("shuffle", "shuffled")), style=RADIO,
              called="Order",
              hover="The order in which the frames fill the tiles, for every layout type: column by column goes by the left edges of the "
                    "tiles, then their tops; shuffled gives the same video the same order every time"),
        Field("randomize_on", MOMENTS, oc, "Move each frame by chance, at most", B, False,
              hover="Each step between two frames is stretched or shortened by chance, by up to half this share of the step, so the "
                    "frames shift along the video; every run draws again", called="Move each frame by chance"),
        Field("randomize_percent", MOMENTS, oc, "", I, 10, after="% of the step", called="Move each frame, %"),
        Field("replace_single_colour_frames", MOMENTS, oc, "Try another frame when a frame is of one colour", B, False,
              hover="A frame of one colour (black, white or any other) is replaced by the frame from the middle of the step to the next "
                    "frame; when that one is of one colour too, the frame stays"),
        Field("intro_on", MOMENTS, io, "Count the first", B, False,
              hover="The first part of the video gets its own step between the frames. \"rarer\" always counts, and the middle "
                    "then takes the frames the intro no longer uses; \"denser\" and \"every\" count only with one frame every so many "
                    "seconds, and for a Mosaic only when the frames that do not fit make the grid larger or more sheets"),
        Field("intro_percent", MOMENTS, io, "", F, 10.0, called="Intro, %"),
        Field("intro_seconds", MOMENTS, io, "", F, 30.0, called="Intro, seconds"),
        Field("intro_unit", MOMENTS, io, "", C, "seconds", CUT_LONG, after="as intro", called="Intro, the unit"),
        Field("intro_density", MOMENTS, io, "and take frames", C, "rarely", DENSITY, style=RADIO, called="Intro, the answer"),
        Field("intro_oftener", MOMENTS, io, "", I, 5, called="Intro, denser"),
        Field("intro_rarely", MOMENTS, io, "", I, 5, called="Intro, rarer"),
        Field("intro_every_seconds", MOMENTS, io, "", F, 10.0, called="Intro, every"),
        Field("outro_on", MOMENTS, io, "Count the last", B, False,
              hover="The last part of the video gets its own step between the frames, from the frame whose next one would fall in it. "
                    "\"rarer\" always counts, and the middle then takes the frames the outro no longer uses; \"denser\" and \"every\" "
                    "count only with one frame every so many seconds, and for a Mosaic only when the frames that do not fit make the "
                    "grid larger or more sheets"),
        Field("outro_percent", MOMENTS, io, "", F, 10.0, called="Outro, %"),
        Field("outro_seconds", MOMENTS, io, "", F, 30.0, called="Outro, seconds"),
        Field("outro_unit", MOMENTS, io, "", C, "seconds", CUT_LONG, after="as outro", called="Outro, the unit"),
        Field("outro_density", MOMENTS, io, "and take frames", C, "rarely", DENSITY, style=RADIO, called="Outro, the answer"),
        Field("outro_oftener", MOMENTS, io, "", I, 5, called="Outro, denser"),
        Field("outro_rarely", MOMENTS, io, "", I, 5, called="Outro, rarer"),
        Field("outro_every_seconds", MOMENTS, io, "", F, 10.0, called="Outro, every"),

        Field("white_border_on", TILES, LOOK, "White border", B, False,
              hover="A white band of this many pixels around the frame of each tile: the frame is that much smaller than its tile"),
        Field("white_border_px", TILES, LOOK, "", I, 5, after="px", called="White border width"),
        Field("outline_on", TILES, LOOK, "Outline", B, True,
              hover="A line of the outline width in pixels at the very edge of each tile, inside the tile"),
        Field("outline_colour", TILES, LOOK, "Colour", COL, "#000000", called="Outline colour"),
        Field("outline_px", TILES, LOOK, "Width", I, 1, called="Outline width"),
        Field("shadow_on", TILES, LOOK, "Drop shadow", B, False,
              hover="The tile's shape in the shadow colour behind each tile, moved the offset in pixels to the bottom right"),
        Field("shadow_colour", TILES, LOOK, "Colour", COL, "#000000", called="Shadow colour"),
        Field("shadow_contour", TILES, LOOK, "All around", B, False,
              hover="The shadow lies around the whole tile, the offset wide on every side, instead of to the bottom right"),
        Field("shadow_opacity", TILES, LOOK, "Opacity", I, 100, called="Shadow opacity", hover="0 is invisible, 100 is solid"),
        Field("shadow_offset", TILES, LOOK, "Offset", I, 3, called="Shadow offset"),
        Field("cut_corners", TILES, LOOK, "Cut corners", B, False,
              hover="A corner of each tile is cut off straight, like the folded corner of a page, as big as a fifth of the tile's "
                    "height; the background shows in the cut"),
        Field("cut_corners_template", TILES, LOOK, "", C, "top_left", CORNER_TEMPLATES, style=MENU, called="Which corners",
              hover="Which corners are cut: one of the four, or two opposite ones"),
        Field("greyscale", TILES, LOOK, "Grey scale", B, False, hover="The frames in grey; the time keeps its colour"),

        Field("time_on", TILES, TIME, "Show the time (00:00:00)", B, True),
        Field("time_font", TILES, TIME, "Choose font", FONT, "Arial", parts=("time_font_size", "time_bold"),
              hover="The largest font size; a wider time gets a smaller font", called="Time font"),
        Field("time_font_size", TILES, TIME, "Font size", I, 14, shown=False, called="Time font size"),
        Field("time_bold", TILES, TIME, "Bold", B, False, shown=False, called="Time bold"),
        Field("time_colour", TILES, TIME, "Colour", COL, "#ffffff", called="Time colour"),
        Field("time_corner", TILES, TIME, "Corner", C, "bottom_right", CORNERS, style=MENU, called="Time corner"),
        Field("time_contour_on", TILES, TIME, "Contour", B, True),
        Field("time_contour_colour", TILES, TIME, "Colour", COL, "#000000", called="Contour colour"),
        Field("time_contour", TILES, TIME, "Width", C, "contour_1",
              (("contour_1", "Contour 1"), ("contour_2", "Contour 2"), ("contour_3", "Contour 3")), style=MENU, called="Contour width"),
        Field("time_opacity", TILES, TIME, "Opacity", I, 100, called="Time opacity"),
        Field("time_max_width_percent", TILES, TIME, "Widest share of the tile", I, 50, after="%",
              hover="A wider time gets a smaller font"),

        Field("header_template", HEADER, HEADER_TEXT, "Header text", T, DEFAULT_TEMPLATE, style=TEMPLATE,
              hover="Each line is a line of the header; a click on a variable in the list puts it where the cursor is. Empty: no header"),
        Field("header_font", HEADER, HEADER_FONT, "Choose font", FONT, "Noto Sans Mono", parts=("header_font_size", "header_bold"),
              called="Header font"),
        Field("header_font_size", HEADER, HEADER_FONT, "Font size", I, 20, shown=False, called="Header font size"),
        Field("header_bold", HEADER, HEADER_FONT, "Bold", B, True, shown=False, called="Header bold"),
        Field("header_colour", HEADER, HEADER_FONT, "Colour", COL, "#ffffff", called="Header colour"),
        Field("header_position", HEADER, HEADER_FONT, "Position", C, "top_left", CORNERS, style=MENU, called="Header position"),
        Field("thousands_with_spaces", HEADER, HEADER_FONT, "Separate thousands by spaces (2 324 MB)", B, True,
              hover="The file size in the header in bytes, MB and GB"),

        Field("background_colour", BACKGROUND, bw, "Background colour", COL, "#000000"),
        Field("background_image_on", BACKGROUND, bw, "Your background", B, False,
              hover="The picture behind the tiles and the header, centred: a larger picture is scaled down to cover the sheet, a smaller "
                    "one keeps its size unless Zoom in pictures smaller than their room is on"),
        Field("background_image", BACKGROUND, bw, "", P, "", called="Background picture"),
        Field("watermark_on", BACKGROUND, bw, "Watermark", B, False,
              hover="The picture over the whole sheet in the chosen corner, inside the margin: a larger picture is scaled down to fit, a "
                    "smaller one keeps its size unless Zoom in pictures smaller than their room is on"),
        Field("watermark_image", BACKGROUND, bw, "", P, "", called="Watermark picture"),
        Field("watermark_transparent_colour", BACKGROUND, bw, "Transparent colour", COL, "#ffffff",
              hover="Pixels of exactly this colour become transparent; the picture's own transparency is kept too"),
        Field("watermark_opacity", BACKGROUND, bw, "Opacity", I, 20, called="Watermark opacity", hover="0 is invisible, 100 is solid"),
        Field("watermark_position", BACKGROUND, bw, "Corner", C, "bottom_right", CORNERS, style=MENU, called="Watermark corner"),
        Field("zoom_small_pictures", BACKGROUND, bw, "Zoom in pictures smaller than their room", B, False,
              hover="Your background and the watermark: a picture smaller than its room is scaled up to fill it"),
        Field("outside_border_on", BACKGROUND, sb, "A line around the whole sheet", B, False,
              hover="A line of one pixel in this colour around the whole sheet, at its very edge"),
        Field("outside_border_colour", BACKGROUND, sb, "Colour", COL, "#ffffff", called="Sheet border colour"),

        Field("own_folder_on", FILES, wh, "Save sheets:", B, False, (("off", "next to each video"), ("on", "in this folder")),
              style=RADIO_DOWN, called="Save sheets in this folder",
              hover="Next to each video, or every sheet in one folder; the folder is made when it is missing"),
        Field("own_folder", FILES, wh, "", P, "", called="The folder for the sheets"),
        Field("preserve_folders", FILES, wh, "Keep the folder structure", B, False,
              hover="The video's own folders are made again inside the folder, from the disk or share the video sits on, so videos of "
                    "the same name from different folders keep their sheets apart"),
        Field("delete_orphans", FILES, wh, "Delete sheets whose video is gone", B, False,
              hover="At Start every picture in the folder whose video has gone is deleted; a picture is kept while its video's folder "
                    "cannot be reached, and one that holds no video is never touched"),
        Field("folder_per_job", FILES, wh, "A folder for each video", B, False,
              hover="Each video's sheets go to a folder of their own, named after the sheet (clip.mp4); when a file of that name is "
                    "there already, after the video without its extension, and otherwise clip.mp4_folder"),
        Field("folder_per_run", FILES, wh, "A new folder for each run", B, False,
              hover="Each Start puts its sheets in a new folder Run_000001, counting up from the numbers already in that folder"),
        Field("naming", FILES, nm, "Name:", C, "default",
              (("default", "the video's name"), ("folder_name", "the folder's name with a number"), ("folder_and_file", "both")), style=RADIO,
              hover="The video's name: clip.mp4.jpg; the folder's name with a number: the name of the video's folder with a number per "
                    "sheet in that folder (Holiday_0001.jpg); both: Holiday_clip.mp4.jpg", called="Name"),
        Field("remove_video_extension", FILES, nm, "Remove the video extension", B, False),
        Field("custom_suffix_on", FILES, nm, "Add a suffix", B, False,
              hover="The text is added to the name just before the extension, exactly as typed (clip.mp4_sheet.jpg)"),
        Field("custom_suffix", FILES, nm, "", T, "", called="Suffix"),
        Field("existing_sheets", FILES, ex, "Videos whose sheets exist:", C, "make_again", (("make_again", "make them again"), ("skip", "skip them")),
              style=RADIO, hover="Skip them: a video is skipped when every file it would make is there already; only the names are "
                                 "looked at, not what is in the files", called="Videos whose sheets exist"),
        Field("name_taken", FILES, ex, "When the name is taken:", C, "overwrite",
              (("overwrite", "write over it"), ("number_other", "add a number if it is another video's sheet"),
               ("number_always", "always add a number")), style=RADIO_DOWN,
              hover="Write over it: the file is replaced. Another video's sheet: the first free number is added (clip.mp4_(COPY_0001).jpg), "
                    "a sheet of this video itself is made again. Always: a sheet never replaces a file, the next run gets the next number",
              called="When the name is taken"),
        Field("output_format", FILES, fi, "File type", C, "jpg",
              (("jpg", "JPG"), ("bmp", "BMP"), ("png", "PNG"), ("tiff", "TIFF")),
              hover="The file type of the sheets, the frame files and the combined picture; BMP and TIFF files are many times "
                    "larger than JPG"),
        Field("jpeg_quality", FILES, fi, "Quality", I, 90, called="JPEG quality"),
        Field("keep_original_date", FILES, fi, "Give the files the video's date and time", B, True,
              hover="The sheet gets the date and time of the video's last change"),

        Field("frame_files_on", EXTRA_FILES, ff, "Also save each frame as a picture", B, False,
              hover="Each frame of a sheet is also saved as a picture of its own next to the sheet, named after it with the frame's "
                    "number from 0000: clip.mp4.0002.jpg"),
        Field("frame_files_effects", EXTRA_FILES, ff, "With the tile effects", B, False,
              hover="Each frame file gets the tile effects and the time of the profile, as its tile on the sheet; the shadow lies "
                    "outside the tile and is left out"),
        Field("frame_files_watermark", EXTRA_FILES, ff, "With the watermark", B, False,
              hover="Each frame file gets the profile's watermark, when it is on, in its corner"),
        Field("frame_files_original_size", EXTRA_FILES, ff, "At the video's own size", B, False,
              hover="Each frame file at the video's own size instead of the size of its tile"),
        Field("frame_files_time_in_name", EXTRA_FILES, ff, "The time in the name", B, False,
              hover="The frame's time is added to the name of each frame file: clip.mp4.0002 - 00-01-05.jpg"),
        Field("combine_on", EXTRA_FILES, op, "Also put all sheets of a run in one picture", B, False,
              hover="After a run, the sheets it made are put in one picture, named after the folder the first video is in "
                    "(_Holiday.all.jpg), in the folder of the first sheet"),
        Field("combine_horizontally", EXTRA_FILES, op, "Side by side", B, False,
              hover="The sheets side by side in one row; otherwise one under the other"),
        Field("combine_pack", EXTRA_FILES, op, "Sheets per picture", T, "All",
              hover="All: every sheet of the run in one picture; a number: a picture per so many sheets, numbered "
                    "(_Holiday.all_pack.0001.jpg)"),

        Field("colour_scheme", GENERAL, "Theme", "", C, "system",  # the key and values of Colours, so every choice made stays (D-030)
              choices=(("light", "Light"), ("dark", "Dark"), ("system", "Follow the system")), style=RADIO_DOWN, called="Theme",
              hover="Light or dark windows; Follow the system switches along with the system"),
        Field("ui_scale", GENERAL, "UI Scaling", "", I, 100, style=SLIDER, called="UI Scaling",  # 50 to 200 %, steps of 5 (D-031)
              hover="How large every window of the program is drawn: its text, buttons, boxes and spacing"),
        Field("update_check", GENERAL, "Check for updates", "", C, UPDATES_DAILY,  # Check now beside it (D-032)
              choices=((UPDATES_DAILY, "Daily"), (UPDATES_WEEKLY, "Weekly"), (UPDATES_MONTHLY, "Monthly"), (UPDATES_OFF, "Off")),
              called="Check for updates", hover="How often the program asks GitHub for a newer version; Check now asks at once"),
        Field("video_extensions", PROGRAM, "Videos", "Video Extensions", T, DEFAULT_EXTENSIONS, style=EXTENSIONS,
              hover="The extensions a file must have to count as a video, for Add Folders, Add Files and a drop on the window; "
                    "the button opens the list to tick them"),
        Field("sheet_timeout", PROGRAM, "Timeouts", "Longest time for one sheet", C, "180", TIMEOUTS,
              hover="A video whose sheet takes longer than this is stopped and fails with a message; the run goes on with the next "
                    "video. One call to ffprobe or ffmpeg keeps its own limit of 60 seconds"),
    ]


FIELDS: tuple[Field, ...] = tuple(_mark_program(_fields()))
BY_KEY: dict[str, Field] = {field.key: field for field in FIELDS}
TABS: tuple[str, ...] = (GENERAL, *PROFILE_PAGES, *SHARED_PAGES[1:])  # the pages, in the order of the Settings window (D-029, D-030)
PROFILE_FIELDS: tuple[Field, ...] = tuple(field for field in FIELDS if not field.program)
PROGRAM_FIELDS: tuple[Field, ...] = tuple(field for field in FIELDS if field.program)
