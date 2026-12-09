"""Where in a video its frames are taken (decision D-003): the first frame at the end of the cut start, the last frame at the start of
the cut end, and the length between divided by (frames - 1), so the frames are spread evenly. Pure: no process is started here."""
import math
from dataclasses import dataclass
from enum import Enum
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "positions.py 2.0.121"

# --- Version history ----------------------------------------------------
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.58: The part between the cuts is a routine of its own, for the timeline's options (D-024)
# v0.0.2: A length or cut that is not a finite number is refused
# v0.0.1: Initial: evenly spread positions between the cut start and the cut end, cuts in seconds or in percent of the length


class CutUnit(Enum):
    SECONDS = "seconds"
    PERCENT = "percent"


@dataclass(frozen=True)
class Cut:
    """A part at the start or the end of a video where no frame is taken."""
    amount: float
    unit: CutUnit = CutUnit.SECONDS

    def seconds_of(self, duration_seconds: float) -> float:
        return self.amount if self.unit is CutUnit.SECONDS else duration_seconds * self.amount / 100


def frame_span(duration_seconds: float, frame_seconds: float, cut_start: Cut = Cut(0), cut_end: Cut = Cut(0)) -> tuple[float, float]:
    """The first and the last position the cuts leave, in seconds. The last possible position is the start of the last frame
    (duration - frame_seconds): a frame asked for at the very end of a video does not exist. When the cuts leave no length between
    them, the whole video is used."""
    if not (math.isfinite(duration_seconds) and math.isfinite(frame_seconds)) or duration_seconds <= 0 or frame_seconds <= 0:
        raise ValueError(_("the length of the video and of one frame must be above zero"))
    for cut in (cut_start, cut_end):
        check_part(cut, _("a cut"))
    last_possible = last_possible_position(duration_seconds, frame_seconds)
    first = cut_start.seconds_of(duration_seconds)
    last = min(duration_seconds - cut_end.seconds_of(duration_seconds), last_possible)
    if last <= first:
        return 0.0, last_possible
    return first, last


def check_part(part: Cut, name: str) -> None:
    """A cut, intro or outro is from 0 seconds, or from 0 to 100 percent of the length."""
    if not math.isfinite(part.amount) or part.amount < 0 or (part.unit is CutUnit.PERCENT and part.amount > 100):
        raise ValueError(_('{name} must be from 0 seconds, or from 0 to 100 percent, not {amount} {value}').format(name=name, amount=part.amount, value=part.unit.value))


def last_possible_position(duration_seconds: float, frame_seconds: float) -> float:
    return max(0.0, duration_seconds - frame_seconds)


def even_positions(first: float, last: float, count: int) -> list[float]:
    """`count` positions from `first` to `last`, the same time apart; one frame is taken in the middle."""
    if count == 1:
        return [(first + last) / 2]
    step = (last - first) / (count - 1)
    return [first + index * step for index in range(count - 1)] + [last]


def frame_positions(duration_seconds: float, frame_seconds: float, count: int, cut_start: Cut = Cut(0), cut_end: Cut = Cut(0)) -> list[float]:
    """`count` positions in seconds, rising, spread evenly over the part the cuts leave (frame_span)."""
    if count < 1:
        raise ValueError(_('the number of frames must be at least 1, not {count}').format(count=count))
    return even_positions(*frame_span(duration_seconds, frame_seconds, cut_start, cut_end), count)
