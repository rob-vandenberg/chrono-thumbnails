"""Every field of a profile (decisions D-007, D-008): its key in the profile file, where it sits in the profile editor, its kind, its
default, and the step from which it takes effect. The profile editor is built from this list, so a field exists in exactly one place.
No field has a minimum or maximum of the program's own (D-007)."""
from dataclasses import dataclass, replace
from enum import Enum

from chrono_thumbnails.core.headertext import DEFAULT_TEMPLATE
from chrono_thumbnails.core.videonames import DEFAULT_EXTENSIONS
from chrono_thumbnails.core.specialgrid import LAYOUT_HELP, PRESETS

# --- Version ------------------------------------------------------------
__version__ = "fields.py 1.0.76"

# --- Version history ----------------------------------------------------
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
    tab: str  # the window the field sits in
    group: str
    label: str
    kind: Kind
    default: FieldValue
    choices: tuple[tuple[str, str], ...] = ()  # (value in the file, text in the editor)
    step: int = WORKING_STEP
    hover: str = ""
    style: str = ""  # for a choice: "radio" or "menu", otherwise a list; for a text: "template" or "picture", otherwise one line;
    # for a whole number: "preset", otherwise a number box
    shown: bool = True  # False for the size and bold of a font: the font's "Choose font" sets them
    parts: tuple[str, ...] = ()  # for a font: the keys of its size and its bold
    program: bool = False  # True for a setting of the program, kept in settings.json and the same for every profile (D-017)
    label_after: bool = False  # the words stand after the box instead of before it, so the line reads as a sentence (D-018 item 16)
    called: str = ""  # the name a message uses for this field; its words on screen when it has none (D-018 item 16)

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
RADIO, MENU = "radio", "menu"  # a choice shown as radio buttons, or as a "Change" button with a menu
EXTENSIONS = "extensions"  # a text of the video extensions, edited in a window of tick boxes (D-017)
TEMPLATE = "template"  # a text of several lines with the clickable variables below it (D-020)
PICTURE = "picture"  # a layout of the Special matrix: a text of several lines in a fixed-width font (D-023)
PRESET = "preset"  # the number of a preset of the Special matrix, shown with its picture (D-023)
SIMPLE_HEIGHT_ORDER = "When several height options are on, the first of As Original, Fit Screen, Force 16:9 and Auto Height counts"  # the Simple matrix's height options (D-022)
HEADER_TEXT, HEADER_FONT = "Header text", "Header font"  # the two sections of the header; the second shows no title (D-020)


SHEET = "Sheet"  # the group every Matrix Type uses: the largest sheet size, the gaps and the margin (D-015)
AUTOMATIC, SIMPLE, SPECIAL = "Automatic Matrix", "Simple Matrix", "Special Matrix"  # the section of each Matrix Type (D-015)
MATRIX_GROUPS: dict[str, str] = {"automatic": AUTOMATIC, "simple": SIMPLE, "special": SPECIAL}  # the group each type shows
LAYOUT = "Layout"  # no window of its own any more; kept for the profile files of 0.0.67 and before
EFFECTS = "Effects"  # the window of the tile effects and the other effects (D-015)
SETTINGS = "Settings"  # the window of the ten former Quick Settings, which belong to the program (D-017)
ENVIRONMENT = "Environment"  # the window of the Environment settings, which belong to the program too (D-017)


def _mark_program(fields: list[Field]) -> list[Field]:
    """Every field of the Settings and the Environment window is a setting of the program, not of a profile (D-017)."""
    return [replace(spec, program=True) if spec.tab in (SETTINGS, ENVIRONMENT) else spec for spec in fields]


def _fields() -> list[Field]:
    """The labels, groups and windows are those of the reference program; the defaults are the owner's values in it (D-015)."""
    o = "Options"
    tl = "Advanced Timeline Control"
    sm = "Special Matrix"
    ns = "Non-16:9 Adjustments"
    mi = "Miscellaneous"
    en = ENVIRONMENT
    st = SETTINGS
    return [
        Field("grid_mode", o, "Matrix Type", "Matrix Type", C, "automatic",
              (("automatic", "Automatic Matrix"), ("simple", "Simple Matrix"), ("special", "Special Matrix")),
              hover="Automatic Matrix works out the grid per video from its length and shape; Simple Matrix uses the X and Y Tiles "
                    "below; Special Matrix uses a preset or a set of your own. The section under this line holds the fields of the "
                    "type you choose"),

        Field("sheet_max_width", o, SHEET, "Largest sheet width (px)", I, 1920),
        Field("sheet_max_height", o, SHEET, "Largest sheet height (px)", I, 1080),
        Field("max_seconds_between_frames", o, "Automatic Matrix", "Longest time between frames (sec)", F, 60.0),
        Field("fewest_rows_square", o, "Automatic Matrix", "Fewest rows (square)", I, 3,
              hover="The rows of the smallest grid for a square video; other shapes get this times the square root of their shape: "
                    "3 gives 5x4 for 16:9 and 8x2 for 9:16"),
        Field("most_rows_square", o, "Automatic Matrix", "Most rows (square)", I, 9,
              hover="The rows of the largest grid for a square video, the same way: 9 gives 15x12 for 16:9; a longer video gets its "
                    "frames further apart"),
        Field("extra_column_percent", o, "Automatic Matrix", "Extra column from (% of a tile left over)", I, 25,
              hover="When at least this share of a tile's width would stay empty, a column more is taken and the tiles get a bit smaller"),

        Field("simple_columns", o, SIMPLE, "X Tiles", I, 8),
        Field("simple_rows", o, SIMPLE, "Y Tiles", I, 7),
        Field("simple_tile_width", o, SIMPLE, "Tile Width", I, 278),
        Field("simple_tile_height", o, SIMPLE, "Tile Height", I, 156,
              hover="The tile height when none of As Original, Fit Screen, Force 16:9 and Auto Height is on; the frame is stretched "
                    "to it. " + SIMPLE_HEIGHT_ORDER),
        Field("simple_auto_height", o, SIMPLE, "Auto Height", B, True,
              hover="The tile height from the video's own shape. " + SIMPLE_HEIGHT_ORDER),
        Field("simple_fit_screen", o, SIMPLE, "Fit Screen", B, False,
              hover="The tiles as large as fits the Largest sheet width and height, at the video's shape; with Use one step of "
                    "only the width is filled and the height of the sheet is free. " + SIMPLE_HEIGHT_ORDER),
        Field("simple_as_original", o, SIMPLE, "As Original", B, False,
              hover="The tiles at the video's own size; Tile Width is not used. " + SIMPLE_HEIGHT_ORDER),
        Field("simple_force_16_9", o, SIMPLE, "Force 16:9", B, False,
              hover="The tile is the Tile Width by 9 / 16 of it; the frame keeps the video's own shape inside it, with black bars "
                    "around it, or the background colour with Use it for 16:9. " + SIMPLE_HEIGHT_ORDER),

        Field("header_template", o, HEADER_TEXT, "Header text", T, DEFAULT_TEMPLATE, style=TEMPLATE,
              hover="Each line is a line of the header; a click on a variable in the list puts it where the cursor is. Empty: no header"),
        Field("header_font", o, HEADER_FONT, "Choose font", FONT, "Roboto Mono", parts=("header_font_size", "header_bold")),
        Field("header_font_size", o, HEADER_FONT, "Font size", I, 20, shown=False),
        Field("header_bold", o, HEADER_FONT, "Bold", B, True, shown=False),
        Field("header_colour", o, HEADER_FONT, "Color", COL, "#ffffff"),
        Field("header_position", o, HEADER_FONT, "Position", C, "top_left", CORNERS, style=MENU),

        Field("white_border_on", EFFECTS, "Other Effects", "Draw a White Border around each tile", B, False,
              hover="A white band of this many pixels around the frame of each tile: the frame is that much smaller than its tile"),
        Field("white_border_px", EFFECTS, "Other Effects", "pixels", I, 5),
        Field("greyscale", EFFECTS, "Other Effects", "Gray Scale Tiles", B, False, hover="The frames in grey; the time text keeps its color"),
        Field("outside_border_on", EFFECTS, "Other Effects", "Outside border", B, False,
              hover="A line of one pixel in this color around the whole sheet, at its very edge, as in the reference program"),
        Field("outside_border_colour", EFFECTS, "Other Effects", "Color", COL, "#ffffff"),
        Field("cut_corners", EFFECTS, "Other Effects", "Cut Corners", B, False,
              hover="A corner of each tile is cut off straight, like the folded corner of a page, as big as a fifth of the tile's "
                    "height; the background shows in the cut"),
        Field("cut_corners_template", EFFECTS, "Other Effects", "Corners", C, "top_left", CORNER_TEMPLATES, style=MENU,
              hover="Which corners are cut: one of the four, or two opposite ones"),

        Field("time_on", EFFECTS, "Tile Effects", "Timestamp (00:00:00)", B, True),
        Field("time_font", EFFECTS, "Tile Effects", "Choose font", FONT, "Arial", parts=("time_font_size", "time_bold"),
              hover="The largest font size; a wider time text gets a smaller font"),
        Field("time_font_size", EFFECTS, "Tile Effects", "Font size", I, 14, shown=False),
        Field("time_bold", EFFECTS, "Tile Effects", "Bold", B, False, shown=False),
        Field("time_colour", EFFECTS, "Tile Effects", "Color", COL, "#ffffff"),
        Field("time_contour_on", EFFECTS, "Tile Effects", "Contour", B, True),
        Field("time_contour_colour", EFFECTS, "Tile Effects", "Contour color", COL, "#000000"),
        Field("time_contour", EFFECTS, "Tile Effects", "Contour width", C, "contour_1",
              (("contour_1", "Contour 1"), ("contour_2", "Contour 2"), ("contour_3", "Contour 3")), style=MENU),
        Field("time_opacity", EFFECTS, "Tile Effects", "Opacity", I, 100),
        Field("time_corner", EFFECTS, "Tile Effects", "Position", C, "bottom_right", CORNERS, style=MENU),
        Field("time_max_width_percent", EFFECTS, "Tile Effects", "Widest share of the tile (%)", I, 50, hover="A wider time text gets a smaller font"),
        Field("outline_on", EFFECTS, "Tile Effects", "Tile outlines", B, True,
              hover="A line of the Outline width in pixels at the very edge of each tile, inside the tile"),
        Field("outline_colour", EFFECTS, "Tile Effects", "Outline color", COL, "#000000"),
        Field("outline_px", EFFECTS, "Tile Effects", "Outline width", I, 1),
        Field("shadow_on", EFFECTS, "Tile Effects", "Drop Shadow", B, False,
              hover="The tile's shape in the shadow color behind each tile, moved the Offset in pixels to the bottom right"),
        Field("shadow_colour", EFFECTS, "Tile Effects", "Shadow color", COL, "#000000"),
        Field("shadow_contour", EFFECTS, "Tile Effects", "Shadow contour", B, False,
              hover="The shadow lies around the whole tile, the Offset wide on every side, instead of to the bottom right"),
        Field("shadow_opacity", EFFECTS, "Tile Effects", "Shadow opacity", I, 100, hover="0 is invisible, 100 is solid"),
        Field("shadow_offset", EFFECTS, "Tile Effects", "Offset", I, 3),

        Field("background_image_on", o, "Background", "Your background", B, False,
              hover="The picture behind the tiles and the header, centred: a larger picture is scaled down to cover the sheet, a smaller "
                    "one keeps its size unless Zoom-in small imported pictures (Miscellaneous window) is on"),
        Field("background_image", o, "Background", "Choose image", P, ""),
        Field("watermark_on", o, "Background", "Watermark", B, False,
              hover="The picture over the whole sheet in the chosen corner, inside the margin: a larger picture is scaled down to fit, a "
                    "smaller one keeps its size unless Zoom-in small imported pictures (Miscellaneous window) is on"),
        Field("watermark_image", o, "Background", "Watermark image", P, ""),
        Field("watermark_transparent_colour", o, "Background", "Transparency Color", COL, "#ffffff",
              hover="Pixels of exactly this color become transparent; the picture's own transparency is kept too"),
        Field("watermark_opacity", o, "Background", "Opacity", I, 20, hover="0 is invisible, 100 is solid"),
        Field("watermark_position", o, "Background", "Position", C, "bottom_right", CORNERS, style=MENU),
        Field("background_colour", o, "Background", "Background color", COL, "#000000"),
        Field("background_for_16_9", o, "Background", "Use it for 16:9", B, False,
              hover="With Force 16:9 (Simple Matrix): the bars around the frame are in the background color instead of black"),

        Field("gap_width", o, SHEET, "Gap Width", I, 5),
        Field("gap_height", o, SHEET, "Gap Height", I, 5),
        Field("margin", o, SHEET, "Margin", I, 5, hover="Around the whole sheet"),

        Field("specific_step_on", tl, "Specific timestep", "Use one step of", B, False,
              hover="A frame every so many seconds instead of the step the places give; the first frame at the end of Cut first with "
                    "Take the very first frame as well, else one step in. Steps past the end of the video are not taken, so places may stay "
                    "empty"),
        Field("specific_step_seconds", tl, "Specific timestep", "seconds, not an even timeline", F, 150.0, label_after=True),
        Field("specific_step_extend", tl, "Specific timestep", "Extend the matrix", B, False,
              hover="The matrix grows until every step has a place: the Automatic Matrix picks a larger grid, the Simple Matrix adds "
                    "rows; a Special Matrix cannot grow, its tiles take the first steps. Off, the Simple Matrix loses rows instead "
                    "when the steps do not fill them, never more than the Y Tiles"),
        Field("main_screenlist", tl, "Specific timestep", "Make the main screenlist", B, False,
              hover="With Multi-Files for the \"Specific timestep\" (Settings): also the one sheet that holds every frame, saved "
                    "under the plain name before the parts; off gives the parts only"),
        Field("randomize_on", tl, "Randomize", "Move each frame by at most", B, False,
              hover="Each step between two frames is stretched or shortened by chance, by up to half this share of the step, so the "
                    "frames shift along the video; every run draws again, as in the reference program"),
        Field("randomize_percent", tl, "Randomize", "% of the step", I, 10, label_after=True),
        Field("cut_start_on", tl, "Cut first", "Leave the first", B, True, called="Cut first"),
        Field("cut_start_percent", tl, "Cut first", "", F, 10.0, called="Cut first, %"),
        Field("cut_start_seconds", tl, "Cut first", "", F, 1.0, called="Cut first, seconds"),
        Field("cut_start_unit", tl, "Cut first", "of the video out", C, "seconds", CUT_LONG, style=RADIO, label_after=True,
              called="Cut first, the unit"),
        Field("cut_end_on", tl, "Cut last", "Leave the last", B, True, called="Cut last"),
        Field("cut_end_percent", tl, "Cut last", "", F, 10.0, called="Cut last, %"),
        Field("cut_end_seconds", tl, "Cut last", "", F, 5.0, called="Cut last, seconds"),
        Field("cut_end_unit", tl, "Cut last", "of the video out", C, "seconds", CUT_LONG, style=RADIO, label_after=True,
              called="Cut last, the unit"),
        Field("first_frame_at_start", tl, "Cut first", "Take the very first frame as well", B, True,
              hover="The first frame sits at the start of the video, or at the end of Cut first when that is on; off, the first frame "
                    "sits one step in. The step itself follows from this box and Take the very last frame as well: with both on the part "
                    "between the cuts is divided by the frames less one, with one of them by the frames, with neither by one more"),
        Field("last_frame_at_end", tl, "Cut last", "Take the very last frame as well", B, True,
              hover="The last frame sits at the end of the video, or at the start of Cut last when that is on; it does nothing while "
                    "Use one step of is on, as in the reference program"),
        Field("intro_on", tl, "Density: Intro", "Count the first", B, False,
              hover="The first part of the video gets its own step between the frames. \"rarer\" always counts, and the middle "
                    "then takes the frames the intro no longer uses; \"denser\" and \"every\" count only with Use one step of "
                    "on, and for the Special Matrix only with Extend the matrix on"),
        Field("intro_percent", tl, "Density: Intro", "", F, 10.0, called="Density Intro, %"),
        Field("intro_seconds", tl, "Density: Intro", "", F, 30.0, called="Density Intro, seconds"),
        Field("intro_unit", tl, "Density: Intro", "as intro", C, "seconds", CUT_LONG, style=RADIO, label_after=True,
              called="Density Intro, the unit"),
        Field("intro_density", tl, "Density: Intro", "and take shots", C, "rarely", DENSITY, style=RADIO,
              called="Density Intro, the answer"),
        Field("intro_oftener", tl, "Density: Intro", "", I, 5, called="Density Intro, denser"),
        Field("intro_rarely", tl, "Density: Intro", "", I, 5, called="Density Intro, rarer"),
        Field("intro_every_seconds", tl, "Density: Intro", "", F, 10.0, called="Density Intro, every"),
        Field("outro_on", tl, "Density: Outro", "Count the last", B, False,
              hover="The last part of the video gets its own step between the frames, from the frame whose next one would fall in it. "
                    "\"rarer\" always counts, and the middle then takes the frames the outro no longer uses; \"denser\" "
                    "and \"every\" count only with Use one step of on, and for the Special Matrix only with Extend the matrix on"),
        Field("outro_percent", tl, "Density: Outro", "", F, 10.0, called="Density Outro, %"),
        Field("outro_seconds", tl, "Density: Outro", "", F, 30.0, called="Density Outro, seconds"),
        Field("outro_unit", tl, "Density: Outro", "as outro", C, "seconds", CUT_LONG, style=RADIO, label_after=True,
              called="Density Outro, the unit"),
        Field("outro_density", tl, "Density: Outro", "and take shots", C, "rarely", DENSITY, style=RADIO,
              called="Density Outro, the answer"),
        Field("outro_oftener", tl, "Density: Outro", "", I, 5, called="Density Outro, denser"),
        Field("outro_rarely", tl, "Density: Outro", "", I, 5, called="Density Outro, rarer"),
        Field("outro_every_seconds", tl, "Density: Outro", "", F, 10.0, called="Density Outro, every"),
        Field("replace_single_colour_frames", tl, "Frames", "Try another frame for a frame of one colour", B, False,
              hover="A frame of one colour (black, white or any other) is replaced by the frame from the middle of the step to the next "
                    "frame, as in the reference program; when that one is of one colour too, the frame stays"),

        Field("timeline_flow", tl, "Timeline Flow", "", C, "row_by_row",
              (("row_by_row", "Row by Row"), ("column_by_column", "Column by Column"), ("shuffle", "Shuffle times")), style=RADIO, called="Timeline Flow",
              hover="The order in which the frames fill the places, for every Matrix Type: Column by Column goes by the left edges of the "
                    "tiles, then their tops; Shuffle times gives the same video the same order every time"),
        Field("special_use", o, SPECIAL, "Use", C, "preset",
              (("preset", "Preset"), ("construction_set", "Construction Set"), ("slot_1", "Slot 1"), ("slot_2", "Slot 2"),
               ("slot_3", "Slot 3")), style=RADIO, hover="The layout of the Special Matrix: the preset below, or one of your own sets"),
        Field("special_preset", o, SPECIAL, "Preset", I, 1, style=PRESET,
              hover=f"The presets 1 to {len(PRESETS)}; # is a small tile, a letter a larger one"),
        Field("special_layout", o, SPECIAL, "Construction Set", T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_1", o, SPECIAL, "Slot 1", T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_2", o, SPECIAL, "Slot 2", T, "", style=PICTURE, hover=LAYOUT_HELP),
        Field("special_slot_3", o, SPECIAL, "Slot 3", T, "", style=PICTURE, hover=LAYOUT_HELP),

        Field("simple_fit_screen_shape", o, SIMPLE, "Adjust Simple Matrix to fit your Screen's Aspect Ratio", B, False,
              hover="For videos that are not 16:9; only with Simple Matrix, Auto Height on and Force 16:9 off: the X x Y tiles "
                    "are laid out in the columns and rows whose sheet comes closest to the shape of the Largest sheet width and height"),
        Field("simple_swap_for_vertical", o, SIMPLE, "Swap Tile Width and Height for Vertical Videos", B, True,
              hover="Tile Width 400 gives 224x400 instead of 400x224 for a vertical video"),

        Field("thousands_with_spaces", mi, "Miscellaneous", "Separate thousands by spaces (2 324 MB vs 2324 MB)", B, True,
              hover="The file size in the header in bytes, MB and GB"),
        Field("zoom_small_pictures", mi, "Miscellaneous", "Zoom-in small imported pictures to fit the Tile frame", B, False,
              hover="Your background and the Watermark: a picture smaller than its room is scaled up to fill it"),

        Field("frame_files_effects", en, "Frame captures", "Apply effects on shot", B, False,
              hover="With Save each frame capture as a separate output file (Settings): each frame file gets the tile effects and the "
                    "time text of the profile, as its tile on the sheet; the shadow lies outside the tile and is left out"),
        Field("frame_files_watermark", en, "Frame captures", "Apply watermark on shot", B, False,
              hover="Each frame file gets the profile's Watermark, when it is on, in its corner"),
        Field("frame_files_original_size", en, "Frame captures", "Keep original frame size", B, False,
              hover="Each frame file at the video's own size instead of the size of its tile"),
        Field("frame_files_time_in_name", en, "Frame captures", "Add time to filename", B, False,
              hover="The frame's time is added to the name of each frame file: clip.mp4.0002 - 00-01-05.jpg"),
        Field("combine_horizontally", en, "Combine", "Horizontally", B, False,
              hover="With Combine all files into one picture (Settings): the sheets side by side in one row; otherwise one under "
                    "the other"),
        Field("combine_pack", en, "Combine", "in pack", T, "All",
              hover="All: every sheet of the run in one picture; a number: a picture per so many sheets, numbered "
                    "(_Holiday.all_pack.0001.jpg)"),
        Field("own_folder", en, "Output folder", "Your folder", P, "",
              hover="The folder for every sheet when Output folder is on (Settings); it is made when it is missing"),
        Field("keep_original_date", en, "Date and time", "Save files with the original Date/Time", B, True,
              hover="The sheet gets the date and time of the video's last change"),
        Field("naming", en, "File naming scheme", "File naming scheme", C, "default",
              (("default", "Default"), ("folder_name", "Based on the Folder name"), ("folder_and_file", "Folder name + File name")), style=RADIO,
              hover="Default: the video's name (clip.mp4.jpg); Based on the Folder name: the name of the video's folder with a number "
                    "per sheet in that folder (Holiday_0001.jpg); Folder name + File name: both (Holiday_clip.mp4.jpg)"),
        Field("prevent_collisions", en, "File naming scheme", "Prevent collisions", B, False,
              hover="A sheet of another video never overwrites this one: when the name is taken by a sheet of another video, the first "
                    "free number is added (clip.mp4_(COPY_0001).jpg); a sheet of this video itself is made again"),
        Field("remove_video_extension", en, "File naming scheme", "Remove video extension", B, False),
        Field("custom_suffix_on", en, "File naming scheme", "Add custom suffix to filenames:", B, False,
              hover="The text is added to the name just before the extension, exactly as typed (clip.mp4_sheet.jpg)"),
        Field("custom_suffix", en, "File naming scheme", "Suffix", T, ""),
        Field("output_format", en, "Picture", "Picture format", C, "jpg",
              (("jpg", "JPG"), ("bmp", "BMP"), ("png", "PNG"), ("tiff", "TIFF")),
              hover="The file type of the sheets, the frame files and the combined picture; BMP and TIFF files are many times "
                    "larger than JPG"),
        Field("jpeg_quality", en, "Picture", "JPEG quality", I, 90),
        Field("video_extensions", en, "Videos", "Video Extensions", T, DEFAULT_EXTENSIONS, style=EXTENSIONS,
              hover="The extensions a file must have to count as a video, for Add Folders, Add Files and a drop on the window; "
                    "the button opens the list to tick them"),
        Field("sheet_timeout", en, "Timeouts", "Longest time for one sheet", C, "180", TIMEOUTS,
              hover="A video whose sheet takes longer than this is stopped and fails with a message; the run goes on with the next "
                    "video. One call to ffprobe or ffmpeg keeps its own limit of 60 seconds"),

        Field("colour_scheme", st, "Settings", "Colours", C, "system",
              choices=(("system", "Follow the system"), ("light", "Light"), ("dark", "Dark")),
              hover="Light or dark windows; Follow the system switches along with the system"),
        Field("own_folder_on", st, "Settings", "Output folder", B, False,
              hover="The sheets go to Your folder (Environment) instead of next to the video"),
        Field("preserve_folders", st, "Settings", "Preserve folders structure", B, False,
              hover="With Output folder on: the video's own folders are made again inside Your folder, from the disk or share the "
                    "video sits on, so videos of the same name from different folders keep their sheets apart"),
        Field("delete_orphans", st, "Settings", "Delete orphan Screenlists in the Output Folder", B, False,
              hover="With Output folder on: at Start every picture in Your folder whose video has gone is deleted; a picture is kept "
                    "while its video's folder cannot be reached, and one that holds no video is never touched"),
        Field("multi_files_on", st, "Settings", "Multi-Files for the \"Specific timestep\"", B, False,
              hover="With Use one step of and Extend the matrix (Advanced Timeline Control) both on: when the steps give more frames "
                    "than one sheet holds, several sheets of the profile's grid (clip.mp4_multi.0001.jpg), each with its stamp "
                    "[001 / 003] in a corner, beside the one sheet that holds every frame"),
        Field("frame_files_on", st, "Settings", "Save each frame capture as a separate output file", B, False,
              hover="Each frame of a sheet is also saved as a picture of its own next to the sheet, named after it with the frame's "
                    "number from 0000: clip.mp4.0002.jpg; its options are in the Environment window"),
        Field("combine_on", st, "Settings", "Combine all files into one picture", B, False,
              hover="After a run, the sheets it made are put in one picture, one under the other, named after the folder the first "
                    "video is in (_Holiday.all.jpg), in the folder of the first sheet; its options are in the Environment window"),
        Field("numbered_names", st, "Settings", "Incremental filenames", B, False,
              hover="A sheet never overwrites a file: when the name is taken, the first free number is added "
                    "(clip.mp4_(COPY_0001).jpg, the next run clip.mp4_(COPY_0002).jpg). It does nothing while Skip is on"),
        Field("folder_per_job", st, "Settings", "Save each job in its own folder", B, False,
              hover="Each video's sheets go to a folder of their own, named after the sheet (clip.mp4); when a file of that name is "
                    "there already, after the video without its extension, and otherwise clip.mp4_folder"),
        Field("folder_per_run", st, "Settings", "Create a new folder for each run", B, False,
              hover="Each Start puts its sheets in a new folder Run_000001, counting up from the numbers already in that folder"),
        Field("skip_existing", st, "Settings", "Skip the video file if ALL output files already EXIST on the disk (content is NOT checked)", B, False),
    ]


FIELDS: tuple[Field, ...] = tuple(_mark_program(_fields()))
BY_KEY: dict[str, Field] = {field.key: field for field in FIELDS}
TABS: tuple[str, ...] = tuple(dict.fromkeys(field.tab for field in FIELDS))  # the windows, the Options window first
PROFILE_FIELDS: tuple[Field, ...] = tuple(field for field in FIELDS if not field.program)
PROGRAM_FIELDS: tuple[Field, ...] = tuple(field for field in FIELDS if field.program)
