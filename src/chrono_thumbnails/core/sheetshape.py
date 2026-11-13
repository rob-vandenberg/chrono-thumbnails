"""The shape of a tile when Cut Corners is on (decision D-025): the reference program cuts a corner off straight, like the folded
corner of a page, as big as a fifth of the tile height. Pure: it gives the corner points, ui/sheeteffects.py draws them."""
from enum import Enum

# --- Version ------------------------------------------------------------
__version__ = "sheetshape.py 0.0.70"

# --- Version history ----------------------------------------------------
# v0.0.70: Initial: the six corner templates of the reference program (D-025)

CUT_SHARE: float = 0.2  # the cut is this share of the tile's height, as in the reference program


class Corners(Enum):
    """Which corners are cut off, as the reference program offers them."""

    TOP_LEFT = "top_left"
    TOP_RIGHT = "top_right"
    BOTTOM_RIGHT = "bottom_right"
    BOTTOM_LEFT = "bottom_left"
    TOP_LEFT_BOTTOM_RIGHT = "tl_br"
    TOP_RIGHT_BOTTOM_LEFT = "tr_bl"


CUT_CORNERS: dict[Corners, tuple[bool, bool, bool, bool]] = {  # (top left, top right, bottom right, bottom left)
    Corners.TOP_LEFT: (True, False, False, False),
    Corners.TOP_RIGHT: (False, True, False, False),
    Corners.BOTTOM_RIGHT: (False, False, True, False),
    Corners.BOTTOM_LEFT: (False, False, False, True),
    Corners.TOP_LEFT_BOTTOM_RIGHT: (True, False, True, False),
    Corners.TOP_RIGHT_BOTTOM_LEFT: (False, True, False, True),
}


def cut_size(height: float) -> float:
    """How far the cut reaches from the corner, along both sides: a fifth of the tile\'s height (D-025)."""
    return max(0.0, height) * CUT_SHARE


def tile_corners(left: float, top: float, width: float, height: float, corners: Corners | None) -> list[tuple[float, float]]:
    """The corner points of the tile, going clockwise from the top left; a cut corner gives two points instead of one. Without a
    template (None) it is the plain rectangle (D-025)."""
    right, bottom = left + width, top + height
    if corners is None or width <= 0 or height <= 0:
        return [(left, top), (right, top), (right, bottom), (left, bottom)]
    cut = min(cut_size(height), width / 2, height / 2)
    top_left, top_right, bottom_right, bottom_left = CUT_CORNERS[corners]
    points: list[tuple[float, float]] = [(left + cut, top) if top_left else (left, top),
                                        (right - cut, top) if top_right else (right, top)]
    if top_right:
        points.append((right, top + cut))
    points.append((right, bottom - cut) if bottom_right else (right, bottom))
    if bottom_right:
        points.append((right - cut, bottom))
    points.append((left + cut, bottom) if bottom_left else (left, bottom))
    if bottom_left:
        points.append((left, bottom - cut))
    if top_left:
        points.append((left, top + cut))
    return points
