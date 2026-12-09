"""Our own profile and program settings, said in the names the block behind a sheet uses (D-028). A field we do not have keeps
the value the block always had, so the row of fields is complete whatever the profile holds."""
from chrono_thumbnails.config.fields import (
    CORNER_BOTTOM_LEFT, CORNER_BOTTOM_RIGHT, CORNER_TOP_LEFT, CORNER_TOP_RIGHT, DENSITY_EACH, DENSITY_OFTENER, DENSITY_RARELY,
    FLOW_ROW_BY_ROW, GRID_SIMPLE, GRID_SPECIAL, NAME_NUMBER_ALWAYS, TILE_FIT_SHEET, TILE_FORCE_16_9, TILE_ORIGINAL, TILE_VIDEO_SHAPE,
    UNIT_PERCENT, UNIT_SECONDS,
)
from chrono_thumbnails.config.choices import (bars_in_background, extends, main_sheet_too, prevent_collisions, several_sheets,
                                              skip_existing, tile_height)
from chrono_thumbnails.config.fields import TIMEOUTS
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.sheetblock import colour_of, font_of

# --- Version ------------------------------------------------------------
__version__ = "blockvalues.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: The corner, density and unit values by their constants (D-034)
# v3.0.131: A stored choice is looked up directly, never replaced by the first one or by 6 (D-034)
# v2.0.100: The merged choices give the block's old fields; Multi-Files comes from the profile (D-029)
# v1.1.78: Initial: the profile and the settings in the block's own names (D-028)

_UNIT_IS_SECONDS = {UNIT_SECONDS: 1, UNIT_PERCENT: 0}  # the block's choice: 0 counts in %, 1 counts in seconds
_CORNERS = {CORNER_TOP_LEFT: 0, CORNER_TOP_RIGHT: 1, CORNER_BOTTOM_RIGHT: 2, CORNER_BOTTOM_LEFT: 3}  # the order of the corner list in the block
_DENSITY = {DENSITY_OFTENER: 0, DENSITY_RARELY: 1, DENSITY_EACH: 2}  # the order of the three answers in the block
def _place_of(value: str, among: tuple[tuple[str, str], ...]) -> int:
    """The place of a choice in its list; the block holds that place, not the value itself. Every stored choice was checked where
    the settings were read, so a value not in the list is a fault of the program and raises, never another choice (D-034)."""
    return [key for key, _label in among].index(value)


def profile_values(profile: Profile) -> dict[str, object]:
    """The fields of the profile that the block knows under a name of its own."""
    simple = profile.text("grid_mode") == GRID_SIMPLE
    values: dict[str, object] = {
        "xTiles": profile.whole("simple_columns") if simple else 0,
        "yTiles": profile.whole("simple_rows") if simple else 0,
        "tileWidth": profile.whole("simple_tile_width") if simple else 0,
        "tileHeight": profile.whole("simple_tile_height") if simple else 0,
        "autoHeight": tile_height(profile) == TILE_VIDEO_SHAPE,
        "fitScreen": tile_height(profile) == TILE_FIT_SHEET,
        "asOriginal": tile_height(profile) == TILE_ORIGINAL,
        "force169": tile_height(profile) == TILE_FORCE_16_9,
        "gapWidth": profile.whole("gap_width"),
        "gapHeight": profile.whole("gap_height"),
        "specificTime": profile.flag("specific_step_on"),
        "specificTimestep": profile.number("specific_step_seconds"),
        "randomize": profile.flag("randomize_on"),
        "randomizePercent": round(profile.number("randomize_percent")),
        "cutFirst": profile.flag("cut_start_on"),
        "cutFirstChoice": _UNIT_IS_SECONDS[profile.text("cut_start_unit")],
        "cutFirstPercents": round(profile.number("cut_start_percent")),
        "cutFirstSeconds": profile.number("cut_start_seconds"),
        "cutLast": profile.flag("cut_end_on"),
        "cutLastChoice": _UNIT_IS_SECONDS[profile.text("cut_end_unit")],
        "cutLastPercents": round(profile.number("cut_end_percent")),
        "cutLastSeconds": profile.number("cut_end_seconds"),
        "captureFirst": profile.flag("first_frame_at_start"),
        "captureLast": profile.flag("last_frame_at_end"),
        "considerFirst": profile.flag("intro_on"),
        "considerFirstChoice": _UNIT_IS_SECONDS[profile.text("intro_unit")],
        "considerFirstPercents": round(profile.number("intro_percent")),
        "considerFirstSeconds": profile.number("intro_seconds"),
        "considerLast": profile.flag("outro_on"),
        "considerLastChoice": _UNIT_IS_SECONDS[profile.text("outro_unit")],
        "considerLastPercents": round(profile.number("outro_percent")),
        "considerLastSeconds": profile.number("outro_seconds"),
        "takeShotsFirstChoice": _DENSITY[profile.text("intro_density")],
        "takeShotsFirstTimesOftener": profile.number("intro_oftener"),
        "takeShotsFirstTimesRarely": profile.number("intro_rarely"),
        "takeShotsFirstSeconds": profile.number("intro_every_seconds"),
        "takeShotsLastChoice": _DENSITY[profile.text("outro_density")],
        "takeShotsLastTimesOftener": profile.number("outro_oftener"),
        "takeShotsLastTimesRarely": profile.number("outro_rarely"),
        "takeShotsLastSeconds": profile.number("outro_every_seconds"),
        "substituteBlackFrames": profile.flag("replace_single_colour_frames"),
        "extendMatrixForSpecificTime": extends(profile),
        "createTheMainPicture": main_sheet_too(profile),
        "simpleMatrixOrTemplate": profile.text("grid_mode") != GRID_SPECIAL,
        "templateNumber": profile.whole("special_preset"),
        "whiteBorders": profile.flag("white_border_on"),
        "whiteBordersSize": profile.whole("white_border_px"),
        # the block counts 1 for row by row, as its own sheets show; Shuffle times has no counterpart there (D-028)
        "timelineDirection": 1 if profile.text("timeline_flow") == FLOW_ROW_BY_ROW else 0,
        "bgColor": colour_of(profile.text("background_colour")),
        "customBG": profile.flag("background_image_on"),
        "customBGPath": profile.text("background_image"),
        "useItFor169": bars_in_background(profile),
        "timeStamp": profile.flag("time_on"),
        "timeFont": font_of(profile.text("time_font"), profile.number("time_font_size"), profile.flag("time_bold")),
        "timeColor": colour_of(profile.text("time_colour")),
        "timeContour": profile.flag("time_contour_on"),
        "timeContourColor": colour_of(profile.text("time_contour_colour")),
        "timeOpacity": profile.whole("time_opacity"),
        "timePosition": _CORNERS[profile.text("time_corner")],
        "grayScale": profile.flag("greyscale"),
        "dropShadow": profile.flag("shadow_on"),
        "shadowColor": colour_of(profile.text("shadow_colour")),
        "shadowContour": profile.flag("shadow_contour"),
        "shadowContourColor": colour_of(profile.text("shadow_colour")),
        "shadowOpacity": profile.whole("shadow_opacity"),
        "shadowOffset": profile.whole("shadow_offset"),
        "waterMark": profile.flag("watermark_on"),
        "waterMarkPath": profile.text("watermark_image"),
        "waterMarkColor": colour_of(profile.text("watermark_transparent_colour")),
        "waterMarkOpacity": profile.whole("watermark_opacity"),
        "detailsFont": font_of(profile.text("header_font"), profile.number("header_font_size"), profile.flag("header_bold")),
        "detailsColor": colour_of(profile.text("header_colour")),
        "cutEdges": profile.flag("cut_corners"),
        "strokeInside": profile.flag("outline_on"),
        "strokeInsideColor": colour_of(profile.text("outline_colour")),
        "strokeOutside": profile.flag("outside_border_on"),
        "strokeOutsideColor": colour_of(profile.text("outside_border_colour")),
    }
    return values


def sheet_values(profile: Profile, program: ProgramSettings) -> dict[str, object]:
    """Everything the block's profile bean holds: the profile itself, and the few of its fields that are a setting of the
    program with us (D-028)."""
    return profile_values(profile) | {"multiFiles": several_sheets(profile)}  # a profile's own since 2.0.100 (D-029)


def program_values(program: ProgramSettings) -> dict[str, object]:
    """The fields of the Environment and the Settings that the block knows under a name of its own."""
    return {
        "separateTiles": program.flag("frame_files_on"),
        "applyEffects": program.flag("frame_files_effects"),
        "applyWatermark": program.flag("frame_files_watermark"),
        "keepOriginalSize": program.flag("frame_files_original_size"),
        "combineInOne": program.flag("combine_on"),
        "horizontally": program.flag("combine_horizontally"),
        "outputToYourFolder": program.flag("own_folder_on"),
        "outputPath": program.text("own_folder"),
        "preserveFS": program.flag("preserve_folders"),
        "addTime": program.flag("frame_files_time_in_name"),
        "classicOutput": True,
        "vtxExt": True,  # our sheets do carry the block
        "removeVideoExt": program.flag("remove_video_extension"),
        "jpegQuality": program.whole("jpeg_quality"),
        "skipExisting": skip_existing(program),
        "itsOwnFolder": program.flag("folder_per_job"),
        "incrementalFilenames": program.text("name_taken") == NAME_NUMBER_ALWAYS,
        "addSuffix": program.flag("custom_suffix_on"),
        "suffix": program.text("custom_suffix"),
        "timeLimit": _place_of(program.text("sheet_timeout"), TIMEOUTS),
        "theSameDateTime": program.flag("keep_original_date"),
        "deleteBrokenVTXInTheOutputFolder": program.flag("delete_orphans"),
        "preventCollisions": 1 if prevent_collisions(program) else 0,
    }
