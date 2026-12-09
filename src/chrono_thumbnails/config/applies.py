"""Which settings do nothing with the others as they stand, and why (D-029): the Settings window greys them out and says why on
hover, so no setting is ever silently ignored. Each rule names the setting, when it applies, and the reason given when it does not."""
from collections.abc import Callable
from dataclasses import dataclass

from chrono_thumbnails.config.fields import (
    DENSITY_EACH, DENSITY_OFTENER, EXISTING_SKIP, FORMAT_JPG, GRID_SPECIAL, NAME_NUMBER_ALWAYS, OVERFLOW_LEAVE_OUT,
    SPECIAL_CONSTRUCTION_SET, SPECIAL_PRESET, SPECIAL_SLOT_1, SPECIAL_SLOT_2, SPECIAL_SLOT_3, TILE_FIXED, TILE_FORCE_16_9,
    TILE_ORIGINAL, TILE_VIDEO_SHAPE,
)
from chrono_thumbnails.config.fields import FieldValue
from chrono_thumbnails.core.language import N_

# --- Version ------------------------------------------------------------
__version__ = "applies.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: The rules name the stored values of the choices by their constants (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.100: Initial (D-029)

type Current = Callable[[str], FieldValue]


@dataclass(frozen=True)
class Rule:
    applies: Callable[[Current], bool]
    reason: str


def _on(key: str) -> Callable[[Current], bool]:
    return lambda current: current(key) is True


def _is(key: str, *values: str) -> Callable[[Current], bool]:
    return lambda current: current(key) in values


def _all(*keys: str) -> Callable[[Current], bool]:
    return lambda current: all(current(key) is True for key in keys)


def _same(keys: tuple[str, ...], applies: Callable[[Current], bool], reason: str) -> dict[str, Rule]:
    return {key: Rule(applies, reason) for key in keys}


STEP = N_("Only with one frame every so many seconds")
RULES: dict[str, Rule] = {
    "simple_tile_width": Rule(lambda current: current("tile_height") != TILE_ORIGINAL, N_("The video's own size sets the width too")),
    "simple_tile_height": Rule(_is("tile_height", TILE_FIXED), N_("Only with a fixed tile height")),
    "bars_in": Rule(_is("tile_height", TILE_FORCE_16_9), N_("Only with a tile height of 16:9")),
    "simple_fit_screen_shape": Rule(_is("tile_height", TILE_VIDEO_SHAPE), N_("Only with a tile height from the video's shape")),
    "special_preset": Rule(_is("special_use", SPECIAL_PRESET), N_("Only when Use is Preset")),
    "special_layout": Rule(_is("special_use", SPECIAL_CONSTRUCTION_SET), N_("Only when Use is Construction Set")),
    "special_slot_1": Rule(_is("special_use", SPECIAL_SLOT_1), N_("Only when Use is Slot 1")),
    "special_slot_2": Rule(_is("special_use", SPECIAL_SLOT_2), N_("Only when Use is Slot 2")),
    "special_slot_3": Rule(_is("special_use", SPECIAL_SLOT_3), N_("Only when Use is Slot 3")),
    "specific_step_seconds": Rule(_on("specific_step_on"), STEP),
    "overflow": Rule(_on("specific_step_on"), STEP),
    "last_frame_at_end": Rule(lambda current: current("specific_step_on") is not True,
                              N_("Does nothing with one frame every so many seconds: the steps decide where the last frame falls")),
    **_same(("cut_start_percent", "cut_start_seconds", "cut_start_unit"), _on("cut_start_on"), N_("Only with Skip the first on")),
    **_same(("cut_end_percent", "cut_end_seconds", "cut_end_unit"), _on("cut_end_on"), N_("Only with Skip the last on")),
    "randomize_percent": Rule(_on("randomize_on"), N_("Only with Move each frame by chance on")),
    **_same(("intro_percent", "intro_seconds", "intro_unit", "intro_density", "intro_oftener", "intro_rarely", "intro_every_seconds"),
            _on("intro_on"), N_("Only with Count the first on")),
    **_same(("outro_percent", "outro_seconds", "outro_unit", "outro_density", "outro_oftener", "outro_rarely", "outro_every_seconds"),
            _on("outro_on"), N_("Only with Count the last on")),
    "white_border_px": Rule(_on("white_border_on"), N_("Only with White border on")),
    **_same(("outline_colour", "outline_px"), _on("outline_on"), N_("Only with Outline on")),
    **_same(("shadow_colour", "shadow_contour", "shadow_opacity", "shadow_offset"), _on("shadow_on"), N_("Only with Drop shadow on")),
    "cut_corners_template": Rule(_on("cut_corners"), N_("Only with Cut corners on")),
    **_same(("time_font", "time_colour", "time_corner", "time_contour_on", "time_opacity", "time_max_width_percent"), _on("time_on"),
            N_("Only with Show the time on")),
    **_same(("time_contour_colour", "time_contour"), _all("time_on", "time_contour_on"), N_("Only with Show the time and Contour on")),
    "background_image": Rule(_on("background_image_on"), N_("Only with Your background on")),
    **_same(("watermark_image", "watermark_transparent_colour", "watermark_opacity", "watermark_position"), _on("watermark_on"),
            N_("Only with Watermark on")),
    "zoom_small_pictures": Rule(lambda current: current("background_image_on") is True or current("watermark_on") is True,
                                N_("Only with Your background or Watermark on")),
    "outside_border_colour": Rule(_on("outside_border_on"), N_("Only with A line around the whole sheet on")),
    **_same(("own_folder", "preserve_folders", "delete_orphans"), _on("own_folder_on"), N_("Only when the sheets are saved in this folder")),
    "custom_suffix": Rule(_on("custom_suffix_on"), N_("Only with Add a suffix on")),
    "jpeg_quality": Rule(_is("output_format", FORMAT_JPG), N_("Only with the file type JPG")),
    **_same(("frame_files_effects", "frame_files_watermark", "frame_files_original_size", "frame_files_time_in_name"),
            _on("frame_files_on"), N_("Only with Also save each frame as a picture on")),
    **_same(("combine_horizontally", "combine_pack"), _on("combine_on"), N_("Only with Also put all sheets of a run in one picture on")),
}


def _dense_counts(current: Current) -> bool:
    """Denser and every of the intro and outro count only with a step of their own, and for a Mosaic only when it may grow (D-024)."""
    return current("specific_step_on") is True and (current("grid_mode") != GRID_SPECIAL or current("overflow") != OVERFLOW_LEAVE_OUT)


DENSE = N_("Only with one frame every so many seconds, and for a Mosaic only when the frames that do not fit make the grid larger or more sheets")
OPTION_RULES: dict[tuple[str, str], Rule] = {  # one answer of a choice that does nothing as things stand
    ("intro_density", DENSITY_OFTENER): Rule(_dense_counts, DENSE),
    ("intro_density", DENSITY_EACH): Rule(_dense_counts, DENSE),
    ("outro_density", DENSITY_OFTENER): Rule(_dense_counts, DENSE),
    ("outro_density", DENSITY_EACH): Rule(_dense_counts, DENSE),
    ("name_taken", NAME_NUMBER_ALWAYS): Rule(lambda current: current("existing_sheets") != EXISTING_SKIP,
                                          N_("Does nothing while the videos whose sheets exist are skipped")),
}


def idle_fields(current: Current, keys: set[str]) -> dict[str, str]:
    """The fields among `keys` that do nothing as things stand, each with its reason."""
    return {key: rule.reason for key, rule in RULES.items() if key in keys and not rule.applies(current)}


def idle_options(current: Current, keys: set[str]) -> dict[tuple[str, str], str]:
    """The answers of choices among `keys` that do nothing as things stand, each with its reason."""
    return {option: rule.reason for option, rule in OPTION_RULES.items() if option[0] in keys and not rule.applies(current)}
