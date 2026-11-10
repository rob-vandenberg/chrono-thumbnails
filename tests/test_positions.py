import pytest

from chrono_thumbnails.core.positions import Cut, CutUnit, frame_positions

# --- Version ------------------------------------------------------------
__version__ = "test_positions.py 0.0.3"

# --- Version history ----------------------------------------------------
# v0.0.3: The project is called Chrono Thumbnails
# v0.0.2: Lengths and cuts that are not finite numbers are refused
# v0.0.1: Initial


def test_frames_are_spread_from_the_cut_start_to_the_cut_end() -> None:
    # decision D-003: the length between the cuts divided by (frames - 1)
    positions = frame_positions(600, 0.04, 20, Cut(10), Cut(19))
    assert positions[0] == 10
    assert positions[-1] == 581
    steps = {round(later - earlier, 9) for earlier, later in zip(positions, positions[1:])}
    assert steps == {round(571 / 19, 9)}


def test_the_last_frame_is_never_past_the_start_of_the_last_frame() -> None:
    positions = frame_positions(600, 0.04, 20)
    assert positions[0] == 0
    assert positions[-1] == pytest.approx(599.96)


def test_cuts_in_percent_are_parts_of_the_length() -> None:
    positions = frame_positions(1000, 0.04, 3, Cut(10, CutUnit.PERCENT), Cut(20, CutUnit.PERCENT))
    assert positions == [100, 450, 800]


def test_one_frame_is_taken_in_the_middle() -> None:
    assert frame_positions(100, 0.04, 1, Cut(10), Cut(10)) == [50]


def test_cuts_that_leave_no_length_use_the_whole_video() -> None:
    assert frame_positions(10, 0.1, 2, Cut(6), Cut(6)) == [0, 9.9]


def test_a_video_shorter_than_one_frame_takes_its_first_frame() -> None:
    assert frame_positions(0.02, 0.04, 3) == [0, 0, 0]


@pytest.mark.parametrize(("duration", "frame", "count", "cut"), [
    (100.0, 0.04, 0, Cut(0)), (0.0, 0.04, 5, Cut(0)), (100.0, 0.0, 5, Cut(0)), (100.0, 0.04, 5, Cut(-1)), (100.0, 0.04, 5, Cut(101, CutUnit.PERCENT)),
    (100.0, 0.04, 5, Cut(float("nan"))), (100.0, 0.04, 5, Cut(float("inf"))), (float("nan"), 0.04, 5, Cut(0)), (float("inf"), 0.04, 5, Cut(0)),
])
def test_impossible_requests_are_refused(duration: float, frame: float, count: int, cut: Cut) -> None:
    with pytest.raises(ValueError):
        frame_positions(duration, frame, count, cut)
