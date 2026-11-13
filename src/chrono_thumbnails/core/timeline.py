"""The options of the Advanced Timeline Control and the Timeline Flow (decision D-024): where the frames are taken, and in which order
they fill the places of the sheet. Every random choice comes from a seed (the video's path and length), so a rerun gives the same
sheet. Pure: no process is started here."""
import bisect
import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from chrono_thumbnails.core.positions import Cut, check_part, even_positions, frame_span, last_possible_position
from chrono_thumbnails.core.specialgrid import Place

# --- Version ------------------------------------------------------------
__version__ = "timeline.py 0.0.58"

# --- Version history ----------------------------------------------------
# v0.0.58: Initial: Timeline Flow, the first and last frame at the very start and end, the specific time step, Randomize, the intro
#          and outro density and the nearby positions for a frame of one colour (D-024)


class Flow(Enum):
    ROW_BY_ROW = "row_by_row"
    COLUMN_BY_COLUMN = "column_by_column"
    SHUFFLE = "shuffle"


class Density(Enum):
    OFTENER = "oftener"  # the factor times as many frames per second as the rest
    RARELY = "rarely"  # the factor times fewer frames per second than the rest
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
    randomize_percent: float | None = None  # each position moves up to this share of the time to its neighbour
    intro: Part | None = None
    outro: Part | None = None


SUBSTITUTE_TRIES: int = 3  # the positions tried for a frame of one colour, up to half way to its neighbour
SEED_SHUFFLE, SEED_RANDOMIZE = "shuffle", "randomize"  # each random choice has its own series, so one never shifts the other


def _check(rules: TimelineRules) -> None:
    if rules.step_seconds is not None and not (math.isfinite(rules.step_seconds) and rules.step_seconds > 0):
        raise ValueError(f"the specific timestep must be above 0 seconds, not {rules.step_seconds}")
    if rules.randomize_percent is not None and not (math.isfinite(rules.randomize_percent) and rules.randomize_percent >= 0):
        raise ValueError(f"Randomize must be from 0 percent, not {rules.randomize_percent}")
    for part, name in ((rules.intro, "the intro"), (rules.outro, "the outro")):
        if part is None:
            continue
        check_part(part.length, name)
        factor = {Density.OFTENER: part.oftener, Density.RARELY: part.rarely, Density.EACH: part.each_seconds}[part.density]
        if not (math.isfinite(factor) and factor > 0):
            raise ValueError(f"the {part.density.value} value of {name} must be above 0, not {factor}")


def _step_count(first: float, last: float, step_seconds: float) -> int:
    """The steps from `first` that fit up to `last`, the first one included."""
    steps = (last - first) / step_seconds
    if not math.isfinite(steps):
        raise ValueError(f"a specific timestep of {step_seconds} seconds gives too many frames")
    return math.floor(steps + 1e-9) + 1  # 600 / 150 may come out as 3.9999999: rounded down that would lose a step


def _extremes(duration_seconds: float, frame_seconds: float, first: float, last: float, rules: TimelineRules) -> tuple[bool, bool]:
    """Whether a frame at the very start and one at the very end are added: only when the spread does not reach there already."""
    spread_end = last if rules.step_seconds is None else first + (_step_count(first, last, rules.step_seconds) - 1) * rules.step_seconds
    return rules.first_at_start and first > 0, rules.last_at_end and spread_end < last_possible_position(duration_seconds, frame_seconds)


def places_needed(duration_seconds: float, frame_seconds: float, rules: TimelineRules) -> int:
    """The places the specific timestep needs for every step (Extend Matrix), the frames at the very start and end included."""
    _check(rules)
    if rules.step_seconds is None:
        raise ValueError("only the specific timestep asks for a number of places")
    first, last = frame_span(duration_seconds, frame_seconds, rules.cut_start, rules.cut_end)
    at_start, at_end = _extremes(duration_seconds, frame_seconds, first, last, rules)
    return _step_count(first, last, rules.step_seconds) + at_start + at_end


def _weight(part: Part) -> float:
    return part.oftener if part.density is Density.OFTENER else 1 / part.rarely


def _density_positions(duration_seconds: float, first: float, last: float, count: int, rules: TimelineRules) -> list[float]:
    """`count` positions from `first` to `last` with the intro's and the outro's density. Each part gets a share of the count - 1
    spaces between the frames: a part of "each" seconds its length / seconds, the others by their length times their weight (the
    rest 1, oftener its factor, rarely 1 / its factor). Within a part the frames are the same time apart."""
    intro_end = first if rules.intro is None else min(max(first, rules.intro.length.seconds_of(duration_seconds)), last)
    outro_start = last if rules.outro is None else max(min(last, duration_seconds - rules.outro.length.seconds_of(duration_seconds)), intro_end)
    parts = [(first, intro_end, rules.intro), (intro_end, outro_start, None), (outro_start, last, rules.outro)]
    spaces = count - 1
    fixed = sum((end - start) / part.each_seconds for start, end, part in parts if part is not None and part.density is Density.EACH)
    weighted = sum((end - start) * (1.0 if part is None else _weight(part)) for start, end, part in parts
                   if part is None or part.density is not Density.EACH)
    room = spaces - fixed
    each_scale, weight_scale = 1.0, room / weighted if room > 0 and weighted > 0 else 0.0
    if weight_scale == 0 and fixed > 0:  # the "each" parts need every space, or there is nothing else: they share all spaces
        each_scale = spaces / fixed
    measures: list[tuple[float, float, float]] = []
    for start, end, part in parts:
        if end <= start:
            continue
        if part is not None and part.density is Density.EACH:
            measures.append((start, end, (end - start) / part.each_seconds * each_scale))
        else:
            measures.append((start, end, (end - start) * (1.0 if part is None else _weight(part)) * weight_scale))
    total = sum(measure for _, _, measure in measures)
    if total <= 0:
        return even_positions(first, last, count)
    bounds: list[float] = []
    running = 0.0
    for _, _, measure in measures:
        running += measure
        bounds.append(running)
    positions: list[float] = []
    for index in range(count):
        wanted = total * index / spaces
        number = min(bisect.bisect_left(bounds, wanted), len(measures) - 1)
        start, end, measure = measures[number]
        before = bounds[number] - measure
        share = (wanted - before) / measure if measure > 0 else 0.0
        positions.append(min(end, max(start, start + share * (end - start))))
    positions[0], positions[-1] = first, last
    return positions


def _randomized(positions: list[float], low: float, high: float, percent: float, generator: random.Random) -> list[float]:
    """Each position moves by a random amount up to `percent` of the time to its neighbour on that side (the cut or the edge of the
    part for the first and the last), never past `low` or `high`; then they are in time order again."""
    moved: list[float] = []
    for index, position in enumerate(positions):
        before = position - (positions[index - 1] if index > 0 else low)
        after = (positions[index + 1] if index + 1 < len(positions) else high) - position
        amount = generator.uniform(-1.0, 1.0)
        shift = amount * percent / 100 * (before if amount < 0 else after)
        moved.append(min(high, max(low, position + shift)))
    return sorted(moved)


def timeline_positions(duration_seconds: float, frame_seconds: float, count: int, rules: TimelineRules, seed: str) -> list[float]:
    """The positions in seconds for at most `count` places, in time order. Fewer only with a specific timestep that has fewer steps.

    1. The spread runs from the end of the cut start to the start of the cut end (D-003 item 6).
    2. The frame at the very start (0 s) and the one at the very end (the start of the last frame) each take a place of their own
       before and after the spread, when the spread does not reach there already and at least one place is left for it.
    3. The spread is even, or follows the intro's and the outro's density, or is one frame every specific timestep from its start
       until the places are full.
    4. Randomize moves the positions of the spread only, within it."""
    if count < 1:
        raise ValueError(f"the number of frames must be at least 1, not {count}")
    _check(rules)
    first, last = frame_span(duration_seconds, frame_seconds, rules.cut_start, rules.cut_end)
    at_start, at_end = _extremes(duration_seconds, frame_seconds, first, last, rules)
    if at_start + at_end > count - 1:
        at_end = False
    if at_start + at_end > count - 1:
        at_start = False
    spread_count = count - at_start - at_end
    if rules.step_seconds is not None:
        steps = min(_step_count(first, last, rules.step_seconds), spread_count)
        spread = [first + index * rules.step_seconds for index in range(steps)]
    elif rules.intro is not None or rules.outro is not None:
        spread = even_positions(first, last, 1) if spread_count == 1 else _density_positions(duration_seconds, first, last, spread_count, rules)
    else:
        spread = even_positions(first, last, spread_count)
    if rules.randomize_percent:
        spread = _randomized(spread, first, last, rules.randomize_percent, random.Random(f"{seed}|{SEED_RANDOMIZE}"))
    return [0.0] * at_start + spread + [last_possible_position(duration_seconds, frame_seconds)] * at_end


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


def substitute_positions(positions: Sequence[float], index: int, tries: int = SUBSTITUTE_TRIES) -> list[float]:
    """The positions tried instead of a frame of one colour: a little later, up to half way to the next position; for the last
    frame a little earlier, up to half way to the one before. None for a frame without a neighbour."""
    here = positions[index]
    if index + 1 < len(positions):
        neighbour = positions[index + 1]
    elif index > 0:
        neighbour = positions[index - 1]
    else:
        return []
    distance = neighbour - here
    if distance == 0:
        return []
    return [here + distance * number / (2 * tries) for number in range(1, tries + 1)]
