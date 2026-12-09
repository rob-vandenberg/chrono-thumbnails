"""The sheet's rules from the profile (decision D-034): the cuts, the Advanced Timeline Control, the seed of Shuffle times, the
Simple matrix, the Special matrix's layout and the size of a frame fitted in its tile. Pure: no picture, no Qt; moved out of
ui/sheetjob.py, which draws the sheets."""
from chrono_thumbnails.config.choices import extends, tile_height
from chrono_thumbnails.config.fields import (BY_KEY, GRID_SPECIAL, SPECIAL_CONSTRUCTION_SET, SPECIAL_SLOT_1, SPECIAL_SLOT_2,
                                             SPECIAL_SLOT_3, TILE_FIT_SHEET, TILE_FORCE_16_9, TILE_ORIGINAL, TILE_VIDEO_SHAPE,
                                             UNIT_PERCENT)
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.core.autogrid import GridError
from chrono_thumbnails.core.positions import Cut, CutUnit
from chrono_thumbnails.core.simplegrid import SimpleGridRules
from chrono_thumbnails.core.specialgrid import PRESETS, SpecialLayout, parse_layout
from chrono_thumbnails.core.timeline import Density, Part, TimelineRules
from chrono_thumbnails.core.webaddress import Video
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "sheetrules.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: Initial: the sheet's rules from the profile, moved out of ui/sheetjob.py (D-034)


def _cut(profile: Profile, prefix: str) -> Cut:
    """Cut first or Cut last: off cuts nothing; on cuts the % or the sec value, whichever is chosen."""
    if not profile.flag(f"{prefix}_on"):
        return Cut(0.0, CutUnit.SECONDS)
    if profile.text(f"{prefix}_unit") == UNIT_PERCENT:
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
        special_matrix=profile.text("grid_mode") == GRID_SPECIAL,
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
        auto_height=tile_height(profile) == TILE_VIDEO_SHAPE,  # one choice, so exactly one of these is on (D-029)
        fit_screen=tile_height(profile) == TILE_FIT_SHEET,
        as_original=tile_height(profile) == TILE_ORIGINAL,
        force_16_9=tile_height(profile) == TILE_FORCE_16_9,
        fit_screen_shape=profile.flag("simple_fit_screen_shape"),
        swap_for_vertical=profile.flag("simple_swap_for_vertical"),
        stepped=profile.flag("specific_step_on"),
    )


OWN_SETS: dict[str, str] = {SPECIAL_CONSTRUCTION_SET: "special_layout", SPECIAL_SLOT_1: "special_slot_1", SPECIAL_SLOT_2: "special_slot_2",
                            SPECIAL_SLOT_3: "special_slot_3"}  # the Special matrix's own sets: the value of Use, the field of its text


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
