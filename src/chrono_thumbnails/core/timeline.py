"""The options of the Advanced Timeline Control and the Timeline Flow (decision D-024): where the frames are taken, and in which order
they fill the places of the sheet. The frames are stepped through the video one by one, as the reference program does: every frame
sits one step after the one before, and the step follows the options at that point of the video. Pure: no process is started here."""
import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from chrono_thumbnails.core.positions import Cut, CutUnit, check_part, frame_span
from chrono_thumbnails.core.specialgrid import Place
from chrono_thumbnails.core.language import N_, _

# --- Version ------------------------------------------------------------
__version__ = "timeline.py 3.0.131"

# --- Version history ----------------------------------------------------
# v3.0.131: A wrong intro or outro names its field as the screen does, in whole translated sentences (D-034)
# v2.0.123: Its messages name the labels the Settings window shows today
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.66: The positions are stepped as in the reference program: the step is the part between the cuts divided by the number of
#          tiles, less one, the same or one more for the Capture boxes; the intro and the outro change the step while the frames
#          fall in them; Randomize stretches each step by chance; a frame of one colour is tried once (D-024)
# v0.0.58: Initial: Timeline Flow, the first and last frame at the very start and end, the specific time step, Randomize, the intro
#          and outro density and the nearby positions for a frame of one colour (D-024)


class Flow(Enum):
    ROW_BY_ROW = "row_by_row"
    COLUMN_BY_COLUMN = "column_by_column"
    SHUFFLE = "shuffle"


class Density(Enum):
    OFTENER = "oftener"  # the step divided by the factor, so the frames come that many times as often
    RARELY = "rarely"  # the step times the factor, so the frames come that many times less often
    EACH = "each"  # one frame every so many seconds


@dataclass(frozen=True)
class Part:
    """The intro or the outro: a part at the start or the end of the video with a density of its own."""
    length: Cut
    density: Density
    oftener: float = 1.0
    rarely: float = 1.0
    each_seconds: float = 1.0


@dataclass(frozen=True)
class TimelineRules:
    cut_start: Cut = Cut(0)
    cut_end: Cut = Cut(0)
    first_at_start: bool = False  # Capture the first frame at the very start
    last_at_end: bool = False  # Capture the last frame at the very end
    step_seconds: float | None = None  # Specific timestep: a frame every so many seconds instead of an even spread
    randomize_percent: float | None = None  # each step is stretched or shortened by chance, up to half this share
    intro: Part | None = None
    outro: Part | None = None
    special_matrix: bool = False  # the Special matrix: "times oftener" and "each" ask for Extend Matrix as well (D-024)
    extend: bool = False  # Extend Matrix


SEED_SHUFFLE = "shuffle"  # Shuffle times keeps its series of its own, so the same video gives the same order every run
TINY: float = 1e-9  # float dust: a frame a billionth of a second past the end is still the last frame of the part
MOST_STEPS: int = 100_000  # the steps counted at most for Extend Matrix, so a tiny step can never run on forever


# The fields of the intro and the outro as the Moments page calls them (config/fields.py), for the messages (D-034)
INTRO_NAMES: dict[CutUnit | Density, str] = {CutUnit.SECONDS: N_("Intro, seconds"), CutUnit.PERCENT: N_("Intro, %"),
                                             Density.OFTENER: N_("Intro, denser"), Density.RARELY: N_("Intro, rarer"),
                                             Density.EACH: N_("Intro, every")}
OUTRO_NAMES: dict[CutUnit | Density, str] = {CutUnit.SECONDS: N_("Outro, seconds"), CutUnit.PERCENT: N_("Outro, %"),
                                             Density.OFTENER: N_("Outro, denser"), Density.RARELY: N_("Outro, rarer"),
                                             Density.EACH: N_("Outro, every")}


def _check(rules: TimelineRules) -> None:
    if rules.step_seconds is not None and not (math.isfinite(rules.step_seconds) and rules.step_seconds >= TINY):
        raise ValueError(_('with Frames: one every, the seconds must be above 0, not {step_seconds}').format(step_seconds=rules.step_seconds))
    if rules.randomize_percent is not None and not (math.isfinite(rules.randomize_percent) and rules.randomize_percent >= 0):
        raise ValueError(_('{name} must be 0 or more, not {amount}').format(name=_(N_("Move each frame, %")), amount=rules.randomize_percent))
    for part, names in ((rules.intro, INTRO_NAMES), (rules.outro, OUTRO_NAMES)):
        if part is None:
            continue
        check_part(part.length, _(names[CutUnit.SECONDS]), _(names[CutUnit.PERCENT]))
        factor = {Density.OFTENER: part.oftener, Density.RARELY: part.rarely, Density.EACH: part.each_seconds}[part.density]
        if not (math.isfinite(factor) and factor > 0):
            raise ValueError(_('{name} must be above 0, not {factor}').format(name=_(names[part.density]), factor=factor))


def base_step(span_seconds: float, count: int, rules: TimelineRules) -> float:
    """The step between two frames before the intro, the outro and Randomize (D-024): the specific timestep when it is on, else
    the part between the cuts divided by the number of tiles less one when both Capture boxes are on, by the number of tiles when
    one of them is, and by one more than the number of tiles when neither is, as the reference program does. So with neither box
    on no frame sits at the start or the end of that part."""
    if rules.step_seconds is not None:
        return rules.step_seconds
    if count < 1:
        raise ValueError(_('the number of frames must be at least 1, not {count}').format(count=count))
    if rules.first_at_start and rules.last_at_end:
        return span_seconds / (count - 1) if count > 1 else span_seconds / (count + 1)
    if rules.first_at_start != rules.last_at_end:
        if count > 1:
            return span_seconds / count
        return 0.0 if rules.first_at_start else span_seconds
    return span_seconds / (count + 1)


def _density_steps_allowed(rules: TimelineRules) -> bool:
    """Whether "times oftener" and "each X sec" change the step: in the reference program only with Use Specific timestep on, and
    then only for the Simple (and our Automatic) matrix, or for the Special matrix with Extend Matrix on. "times rarely" always
    changes it (D-024)."""
    return rules.step_seconds is not None and (not rules.special_matrix or rules.extend)


def _part_length(part: Part | None, span_seconds: float) -> float:
    """The length of the intro or the outro, in seconds of the part between the cuts; never longer than that part."""
    if part is None:
        return 0.0
    return min(max(0.0, part.length.seconds_of(span_seconds)), span_seconds)


def _part_lengths(rules: TimelineRules, span_seconds: float) -> tuple[float, float]:
    """The lengths of the intro and the outro; when together they are longer than the part between the cuts, both are made
    smaller in proportion, as the reference program does (D-024)."""
    intro = _part_length(rules.intro, span_seconds)
    outro = _part_length(rules.outro, span_seconds)
    together = intro + outro
    if together > span_seconds > 0:
        scale = span_seconds / together
        return intro * scale, outro * scale
    return intro, outro


def _part_step(part: Part, base: float, part_length: float, rules: TimelineRules) -> float:
    """The step while the frames fall in the intro or the outro."""
    if part.density is Density.RARELY:
        return base * part.rarely
    if not _density_steps_allowed(rules):
        return base
    if part.density is Density.OFTENER:
        return base / part.oftener
    return min(part.each_seconds, part_length) if part_length > 0 else part.each_seconds


def _middle_step(span_seconds: float, base: float, intro_length: float, outro_length: float, rules: TimelineRules) -> float:
    """The step between the intro and the outro when one of them takes its frames "times rarely" and the specific timestep is off:
    the middle gets the frames the intro and the outro no longer use, so the sheet still holds as many frames (D-024)."""
    middle = span_seconds - intro_length - outro_length
    if middle <= 0 or base <= 0:
        return base
    frames = span_seconds / base
    if rules.intro is not None and intro_length > 0:
        intro_step = _part_step(rules.intro, base, intro_length, rules)
        frames -= intro_length / intro_step if intro_step > 0 else 0.0
    if rules.outro is not None and outro_length > 0:
        outro_step = _part_step(rules.outro, base, outro_length, rules)
        frames -= outro_length / outro_step if outro_step > 0 else 0.0
    return middle / frames if frames > 0 else base


def _rarely_part(rules: TimelineRules) -> bool:
    """Whether the intro or the outro takes its frames "times rarely"."""
    return ((rules.intro is not None and rules.intro.density is Density.RARELY)
            or (rules.outro is not None and rules.outro.density is Density.RARELY))


def _step_at(elapsed: float, span_seconds: float, base: float, intro_length: float, outro_length: float, rules: TimelineRules,
             generator: random.Random | None) -> float:
    """The step from a frame at `elapsed` seconds into the part between the cuts to the next frame (D-024): the intro's step while
    the next frame still falls in the intro, the outro's step once it falls in the outro, else the step of the middle; Randomize
    stretches or shortens it by chance."""
    step = base
    taken = False
    if rules.intro is not None and intro_length > 0:
        candidate = _part_step(rules.intro, base, intro_length, rules)
        if elapsed + candidate <= intro_length:
            step, taken = candidate, True
    if not taken and rules.outro is not None and outro_length > 0:
        candidate = _part_step(rules.outro, base, outro_length, rules)
        if elapsed + candidate > span_seconds - outro_length:
            step, taken = candidate, True
    if not taken and rules.step_seconds is None and _rarely_part(rules) and elapsed >= intro_length:
        step = _middle_step(span_seconds, base, intro_length, outro_length, rules)
    if generator is not None and rules.randomize_percent:
        step += step * rules.randomize_percent / 100 * (0.5 - generator.random())
    return max(0.0, min(step, span_seconds))


def _walk(span_seconds: float, base: float, intro_length: float, outro_length: float, rules: TimelineRules,
          generator: random.Random | None, count: int | None) -> list[float]:
    """The positions in seconds from the start of the part between the cuts: the first at 0 with Capture the first frame at the
    very start, else one step in; then one step after the other. `count` positions, or every step that fits the part when it is
    None (Extend Matrix). A step of 0 seconds stops the walk, so a value that leads nowhere can never run on forever."""
    positions: list[float] = []
    elapsed = 0.0
    while count is None or len(positions) < count:
        step = _step_at(elapsed, span_seconds, base, intro_length, outro_length, rules, generator)
        if not positions:
            elapsed = 0.0 if rules.first_at_start else step
        elif step <= 0:
            break  # a step of nothing would give the same frame again
        else:
            elapsed += step
        # a frame never lands past the end of the part: the places that are left stay background, as for a specific timestep
        # that has fewer steps than places
        if elapsed > span_seconds + max(TINY, span_seconds * TINY) or len(positions) >= MOST_STEPS:
            break
        positions.append(min(elapsed, span_seconds))
    return positions


def places_needed(duration_seconds: float, frame_seconds: float, rules: TimelineRules) -> int:
    """The places the specific timestep needs for every step (Extend Matrix), at least one (D-024)."""
    _check(rules)
    if rules.step_seconds is None:
        raise ValueError(_("only Frames: one every asks for a number of places"))
    first, last = frame_span(duration_seconds, frame_seconds, rules.cut_start, rules.cut_end)
    span = last - first
    intro_length, outro_length = _part_lengths(rules, span)
    walked = _walk(span, rules.step_seconds, intro_length, outro_length, rules, None, None)
    if len(walked) >= MOST_STEPS:
        raise ValueError(_('with Frames: one every {step_seconds} seconds there are too many frames').format(step_seconds=rules.step_seconds))
    return max(1, len(walked))


def timeline_positions(duration_seconds: float, frame_seconds: float, count: int | None, rules: TimelineRules) -> list[float]:
    """The positions in seconds for at most `count` places, in time order, or every step up to the end of the part the cuts leave
    when `count` is None (a specific timestep, before the grid is known). There are fewer positions than places when the steps
    reach the end of that part first.

    1. The frames are stepped through the part the cuts leave, from the end of the cut start to the start of the cut end.
    2. The first frame sits at the start of that part with Capture the first frame at the very start, else one step into it; the
       step itself follows from the Capture boxes (base_step), so with neither box on no frame sits at either end.
    3. Capture the last frame at the very end pulls the last frame to the end of that part, but not with a specific timestep, as
       in the reference program.
    4. The intro, the outro and Randomize change the step along the way (_step_at)."""
    if count is not None and count < 1:
        raise ValueError(_('the number of frames must be at least 1, not {count}').format(count=count))
    _check(rules)
    if count is None and rules.step_seconds is None:
        raise ValueError(_("only Frames: one every gives the positions without a number of places"))
    first, last = frame_span(duration_seconds, frame_seconds, rules.cut_start, rules.cut_end)
    span = last - first
    base = base_step(span, count if count is not None else 1, rules)
    intro_length, outro_length = _part_lengths(rules, span)
    generator = random.Random() if rules.randomize_percent else None  # a new draw every run, as the reference program does
    walked = _walk(span, base, intro_length, outro_length, rules, generator, count)
    if rules.step_seconds is not None:  # a step that runs past the end gives fewer frames than places
        if not walked:
            walked = [0.0]
    elif rules.last_at_end and walked:
        walked[-1] = span
    return [first + elapsed for elapsed in walked]


def place_order(places: Sequence[Place], flow: Flow, seed: str) -> list[int]:
    """The numbers of the places in the order the frames fill them: Row by Row by their top left corners, row by row; Column by
    Column by their left edges, then their tops; Shuffle times in an order drawn from the seed."""
    numbers = list(range(len(places)))
    if flow is Flow.COLUMN_BY_COLUMN:
        return sorted(numbers, key=lambda number: (places[number].left, places[number].top))
    numbers.sort(key=lambda number: (places[number].top, places[number].left))
    if flow is Flow.SHUFFLE:
        random.Random(f"{seed}|{SEED_SHUFFLE}").shuffle(numbers)
    return numbers


def substitute_positions(positions: Sequence[float], index: int) -> list[float]:
    """The position tried instead of a frame of one colour: the middle of the step to the next frame, as the reference program
    does; for the last frame the middle of the step to the one before. Empty for a frame without a neighbour (D-024)."""
    here = positions[index]
    if index + 1 < len(positions):
        neighbour = positions[index + 1]
    elif index > 0:
        neighbour = positions[index - 1]
    else:
        return []
    if neighbour == here:
        return []
    return [(here + neighbour) / 2]
