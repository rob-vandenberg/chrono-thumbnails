"""Where in a video its frames are taken (decision D-003): the first frame at the end of the cut start, the last frame at the start of
the cut end, and the length between divided by (frames - 1), so the frames are spread evenly. Pure: no process is started here."""
import math
from dataclasses import dataclass
from enum import Enum

# --- Version ------------------------------------------------------------
__version__ = "positions.py 0.0.2"

# --- Version history ----------------------------------------------------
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


def frame_positions(duration_seconds: float, frame_seconds: float, count: int, cut_start: Cut = Cut(0), cut_end: Cut = Cut(0)) -> list[float]:
    """`count` positions in seconds, rising. The last possible position is the start of the last frame (duration - frame_seconds): a
    frame asked for at the very end of a video does not exist. When the cuts leave no length between them, the whole video is used."""
    if count < 1:
        raise ValueError(f"the number of frames must be at least 1, not {count}")
    if not (math.isfinite(duration_seconds) and math.isfinite(frame_seconds)) or duration_seconds <= 0 or frame_seconds <= 0:
        raise ValueError("the length of the video and of one frame must be above zero")
    for cut in (cut_start, cut_end):
        if not math.isfinite(cut.amount) or cut.amount < 0 or (cut.unit is CutUnit.PERCENT and cut.amount > 100):
            raise ValueError(f"a cut must be from 0 seconds, or from 0 to 100 percent, not {cut.amount} {cut.unit.value}")
    last_possible = max(0.0, duration_seconds - frame_seconds)
    first = cut_start.seconds_of(duration_seconds)
    last = min(duration_seconds - cut_end.seconds_of(duration_seconds), last_possible)
    if last <= first:
        first, last = 0.0, last_possible
    if count == 1:
        return [(first + last) / 2]
    step = (last - first) / (count - 1)
    return [first + index * step for index in range(count - 1)] + [last]
