"""Every field of a profile (decisions D-007, D-008): its key in the profile file, where it sits in the profile editor, its kind, its
default, and the step from which it takes effect. The profile editor is built from this list, so a field exists in exactly one place.
No field has a minimum or maximum of the program's own (D-007)."""
from dataclasses import dataclass
from enum import Enum

# --- Version ------------------------------------------------------------
__version__ = "fields.py 0.0.1"

# --- Version history ----------------------------------------------------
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
    tab: str
    group: str
    label: str
    kind: Kind
    default: FieldValue
    choices: tuple[tuple[str, str], ...] = ()  # (value in the file, text in the editor)
    step: int = WORKING_STEP
    hover: str = ""

    @property
    def takes_effect(self) -> bool:
        return self.step <= WORKING_STEP


CORNERS = (("top_left", "Top left"), ("top_right", "Top right"), ("bottom_left", "Bottom left"), ("bottom_right", "Bottom right"))
CUT_UNITS = (("seconds", "seconds"), ("percent", "% of the video"))
DENSITY = (("more", "times more often"), ("fewer", "times less often"), ("every", "one every so many seconds"))
B, I, F, T, C, COL, FONT, P = Kind.BOOL, Kind.INT, Kind.FLOAT, Kind.TEXT, Kind.CHOICE, Kind.COLOUR, Kind.FONT, Kind.PATH


def _fields() -> list[Field]:
    g = "Grid"
    t = "Time positions"
    h = "Header"
    tt = "Time text"
    e = "Thumbnail effects"
    bg = "Background"
    o = "Output"
    return [
        Field("grid_mode", g, "Grid", "Grid mode", C, "automatic", (("automatic", "Automatic"), ("simple", "Simple matrix"), ("special", "Special matrix")),
              hover="Automatic works out the grid per video from its length and shape"),
        Field("sheet_max_width", g, "Automatic", "Largest sheet width (px)", I, 1920),
        Field("sheet_max_height", g, "Automatic", "Largest sheet height (px)", I, 1080),
        Field("max_seconds_between_frames", g, "Automatic", "Longest time between frames (s)", F, 60.0),
        Field("smallest_frame_count", g, "Automatic", "Fewest frames per sheet", I, 20, hover="A short video still gets this many frames"),
        Field("smallest_thumbnail_width", g, "Automatic", "Smallest thumbnail width (px)", I, 162,
              hover="Below this size a long video gets fewer frames, further apart"),
        Field("smallest_thumbnail_height", g, "Automatic", "Smallest thumbnail height (px)", I, 92,
              hover="Below this size a long video gets fewer frames, further apart"),
        Field("margin", g, "Spacing", "Margin around the sheet (px)", I, 5),
        Field("gap_width", g, "Spacing", "Gap between columns (px)", I, 5),
        Field("gap_height", g, "Spacing", "Gap between rows (px)", I, 5),
        Field("simple_columns", g, "Simple matrix", "Columns", I, 5, step=4),
        Field("simple_rows", g, "Simple matrix", "Rows", I, 4, step=4),
        Field("simple_tile_width", g, "Simple matrix", "Tile width (px)", I, 400, step=4),
        Field("simple_height_mode", g, "Simple matrix", "Tile height", C, "auto",
              (("auto", "Automatic"), ("fit_screen", "Fit the screen"), ("as_original", "As the original"), ("force_16_9", "Forced 16:9")), step=4),
        Field("simple_fit_screen_shape", g, "Simple matrix", "Fit the matrix to the screen's shape", B, False, step=4,
              hover="For videos that are not 16:9"),
        Field("simple_swap_for_vertical", g, "Simple matrix", "Swap tile width and height for vertical videos", B, True, step=4),
        Field("special_preset", g, "Special matrix", "Preset", I, 1, step=4),
        Field("special_layout", g, "Special matrix", "Own layout", T, "", step=4, hover="Made with the construction set"),
        Field("timeline_flow", g, "Order", "Order of the frames", C, "row_by_row",
              (("row_by_row", "Row by row"), ("column_by_column", "Column by column"), ("shuffle", "Shuffled")), step=5),

        Field("cut_start_amount", t, "Cuts", "Skip at the start", F, 1.0),
        Field("cut_start_unit", t, "Cuts", "Unit of the start", C, "seconds", CUT_UNITS),
        Field("cut_end_amount", t, "Cuts", "Skip at the end", F, 5.0),
        Field("cut_end_unit", t, "Cuts", "Unit of the end", C, "seconds", CUT_UNITS),
        Field("first_frame_at_start", t, "Cuts", "Take the first frame at the very start", B, False, step=5),
        Field("last_frame_at_end", t, "Cuts", "Take the last frame at the very end", B, False, step=5),
        Field("specific_step_on", t, "Specific time step", "Use a fixed time step instead of an even spread", B, False, step=5),
        Field("specific_step_seconds", t, "Specific time step", "Time step (s)", F, 150.0, step=5),
        Field("specific_step_extend", t, "Specific time step", "Extend the matrix", B, False, step=5),
        Field("randomize_on", t, "Randomize", "Randomize the positions", B, False, step=5),
        Field("randomize_percent", t, "Randomize", "By this % of the time step", I, 10, step=5),
        Field("intro_on", t, "Intro", "Treat the start as an intro", B, False, step=5),
        Field("intro_amount", t, "Intro", "Intro length", F, 30.0, step=5),
        Field("intro_unit", t, "Intro", "Unit of the intro", C, "seconds", CUT_UNITS, step=5),
        Field("intro_density", t, "Intro", "Frames in the intro", C, "fewer", DENSITY, step=5),
        Field("intro_factor", t, "Intro", "Times", I, 5, step=5),
        Field("intro_every_seconds", t, "Intro", "Every (s)", F, 10.0, step=5),
        Field("outro_on", t, "Outro", "Treat the end as an outro", B, False, step=5),
        Field("outro_amount", t, "Outro", "Outro length", F, 30.0, step=5),
        Field("outro_unit", t, "Outro", "Unit of the outro", C, "seconds", CUT_UNITS, step=5),
        Field("outro_density", t, "Outro", "Frames in the outro", C, "fewer", DENSITY, step=5),
        Field("outro_factor", t, "Outro", "Times", I, 5, step=5),
        Field("outro_every_seconds", t, "Outro", "Every (s)", F, 10.0, step=5),
        Field("replace_single_colour_frames", t, "Frames", "Replace a single-colour frame by a nearby one", B, False, step=5),

        Field("header_on", h, "Header", "Show the header", B, True),
        Field("header_font", h, "Header", "Font", FONT, "DejaVu Sans"),
        Field("header_font_size", h, "Header", "Font size (px)", I, 20),
        Field("header_bold", h, "Header", "Bold", B, True),
        Field("header_colour", h, "Header", "Text colour", COL, "#ffffff"),
        Field("header_position", h, "Header", "Position", C, "top_left", CORNERS),
        Field("show_folder", h, "Details", "Folder", B, False),
        Field("show_file_name", h, "Details", "File name", B, True),
        Field("size_unit", h, "Details", "File size", C, "mb", (("none", "Not shown"), ("gb", "GB"), ("mb", "MB"), ("b", "Bytes"))),
        Field("show_resolution", h, "Details", "Resolution", B, True),
        Field("show_fps", h, "Details", "Frames per second", B, False),
        Field("show_duration", h, "Details", "Length", B, True),
        Field("show_video_details", h, "Details", "Video details", B, False),
        Field("show_bitrate", h, "Details", "Bitrate (Mb/s)", B, True),
        Field("show_audio_details", h, "Details", "Audio details", B, False),
        Field("show_subtitles", h, "Details", "Subtitles", B, False),
        Field("comment_on", h, "Comment", "Show a comment", B, False, step=5),
        Field("comment_text", h, "Comment", "Comment", T, "", step=5),
        Field("thousands_with_spaces", h, "Numbers", "Separate thousands with spaces (2 324 MB)", B, True, step=5),

        Field("time_on", tt, "Time text", "Show the time in each thumbnail", B, True),
        Field("time_font", tt, "Time text", "Font", FONT, "DejaVu Sans"),
        Field("time_font_size", tt, "Time text", "Largest font size (px)", I, 14),
        Field("time_bold", tt, "Time text", "Bold", B, False),
        Field("time_max_width_percent", tt, "Time text", "Widest share of the thumbnail (%)", I, 50,
              hover="A wider time text gets a smaller font"),
        Field("time_colour", tt, "Time text", "Colour", COL, "#ffffff"),
        Field("time_contour", tt, "Time text", "Contour", C, "thin", (("none", "None"), ("thin", "Thin"), ("medium", "Medium"), ("thick", "Thick"))),
        Field("time_contour_colour", tt, "Time text", "Contour colour", COL, "#000000"),
        Field("time_opacity", tt, "Time text", "Opacity (%)", I, 100),
        Field("time_corner", tt, "Time text", "Corner", C, "bottom_right", CORNERS),

        Field("outline_on", e, "Outline", "Outline around each thumbnail", B, False, step=5),
        Field("outline_colour", e, "Outline", "Outline colour", COL, "#000000", step=5),
        Field("shadow_on", e, "Drop shadow", "Drop shadow", B, False, step=5),
        Field("shadow_colour", e, "Drop shadow", "Shadow colour", COL, "#000000", step=5),
        Field("shadow_contour", e, "Drop shadow", "Shadow contour", B, False, step=5),
        Field("shadow_opacity", e, "Drop shadow", "Shadow opacity (%)", I, 100, step=5),
        Field("shadow_offset", e, "Drop shadow", "Shadow offset (px)", I, 3, step=5),
        Field("white_border_on", e, "Borders", "White border around each thumbnail", B, False, step=5),
        Field("white_border_px", e, "Borders", "White border width (px)", I, 5, step=5),
        Field("outside_border_on", e, "Borders", "Border around the sheet", B, False, step=5),
        Field("outside_border_colour", e, "Borders", "Sheet border colour", COL, "#ffffff", step=5),
        Field("greyscale", e, "Look", "Greyscale thumbnails", B, False, step=5),
        Field("cut_corners", e, "Look", "Cut corners", B, False, step=5),

        Field("background_colour", bg, "Background", "Background colour", COL, "#000000"),
        Field("background_image_on", bg, "Background", "Own background image", B, False, step=5),
        Field("background_image", bg, "Background", "Background image", P, "", step=5),
        Field("watermark_on", bg, "Watermark", "Watermark", B, False, step=5),
        Field("watermark_image", bg, "Watermark", "Watermark image", P, "", step=5),
        Field("watermark_transparent_colour", bg, "Watermark", "Transparent colour", COL, "#ffffff", step=5),
        Field("watermark_opacity", bg, "Watermark", "Watermark opacity (%)", I, 20, step=5),
        Field("watermark_position", bg, "Watermark", "Watermark position", C, "bottom_right", CORNERS, step=5),
        Field("zoom_small_pictures", bg, "Watermark", "Zoom small imported pictures to fit the tile", B, False, step=5),

        Field("output_format", o, "Picture", "Picture format", C, "jpg", (("jpg", "JPEG"), ("png", "PNG"))),
        Field("jpeg_quality", o, "Picture", "JPEG quality", I, 90),
        Field("output_place", o, "Place", "Save the sheet", C, "video_folder",
              (("video_folder", "Next to the video"), ("one_level_up", "One folder up"), ("named_folder", "In a named folder one level up")),
              hover="Next to the video takes effect now; the others in a later version"),
        Field("named_folder", o, "Place", "Named folder", T, "", step=5),
        Field("folder_per_job", o, "Place", "A folder per video, named after it", B, False, step=5),
        Field("folder_per_run", o, "Place", "A new folder for each run", B, False, step=5),
        Field("keep_original_date", o, "Place", "Give the sheet the video's date and time", B, False, step=5),
        Field("skip_existing", o, "Place", "Skip a video whose sheet already exists", B, True),
        Field("naming", o, "Name", "File name", C, "default",
              (("default", "The video's name"), ("folder_name", "The folder's name"), ("folder_and_file", "Folder and video name")),
              hover="The video's name takes effect now; the others in a later version"),
        Field("remove_video_extension", o, "Name", "Leave out the video's extension", B, True),
        Field("prevent_collisions", o, "Name", "Never overwrite another sheet", B, False, step=5),
        Field("numbered_names", o, "Name", "Numbered file names", B, False, step=5),
        Field("custom_suffix", o, "Name", "Own suffix", T, "", step=5),
    ]


FIELDS: tuple[Field, ...] = tuple(_fields())
BY_KEY: dict[str, Field] = {field.key: field for field in FIELDS}
TABS: tuple[str, ...] = tuple(dict.fromkeys(field.tab for field in FIELDS))
