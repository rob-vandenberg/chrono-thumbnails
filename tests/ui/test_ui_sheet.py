import threading
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QFontMetrics, QImage
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, GridError, sheet_size
from chrono_thumbnails.core.videoinfo import parse_ffprobe_json
from chrono_thumbnails.engine.grab import Frame
from chrono_thumbnails.ui.sheet import SheetLayout, clock, draw_sheet, header_font, header_height, header_lines, time_font
from chrono_thumbnails.core.positions import Cut, CutUnit
from chrono_thumbnails.ui import sheetjob
from chrono_thumbnails.ui.sheetjob import make_sheet, make_sheet_image, not_yet_working, output_path
from tests.conftest import VideoSamples

# --- Version ------------------------------------------------------------
__version__ = "test_ui_sheet.py 0.0.59"

# --- Version history ----------------------------------------------------
# v0.0.59: The file size in bytes has its thousands separated by spaces by default (D-025)
# v0.0.57: The Special matrix is no longer a later choice (D-023)
# v0.0.56: The Simple matrix makes its sheet; Special matrix is the later choice; a sheet too large fails before the frames
# v0.0.38: The quick profile asks for one row instead of tiny tile sizes
# v0.0.35: The expected folder is written as the system writes it; a sheet no computer can hold, so the test means the same everywhere
# v0.0.26: The fast profile no longer sets the fewest frames, which is gone (D-003)
# v0.0.20: The header is the header text with its variables filled in (D-020)
# v0.0.5: The place, name, skip and picture format come from the program's settings (D-017)
# v0.0.4: The project is called Chrono Thumbnails
# v0.0.3: The fields of the reference program: Cut first and Cut last, the contour, another output folder
# v0.0.2: A long video name, a sheet too large to make
# v0.0.1: Initial

INFO = parse_ffprobe_json('{"streams": [{"codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080, "avg_frame_rate": "25/1"},'
                          ' {"codec_type": "audio", "codec_name": "aac"}], "format": {"duration": "1200", "size": "104857600", "bit_rate": "4000000"}}')


def fast_profile() -> Profile:
    profile = Profile("fast")
    for key, value in (("sheet_max_width", 400), ("sheet_max_height", 300), ("fewest_rows_square", 1), ("cut_start_on", False),
                       ("cut_end_on", False)):
        profile.set(key, value)
    return profile


def test_the_header_is_the_header_text_with_the_details_of_the_video(qtbot: QtBot) -> None:
    # D-020: the person's own text; each variable becomes that detail of the video
    profile = Profile("x")
    video = Path("/videos/clip.mp4")
    assert header_lines(video, INFO, profile) == ["File Name  : clip.mp4", "Resolution : 1920x1080", "Duration   : 00:20:00"]
    profile.set("header_template", "%folder% | %filesize_gb% | %filesize_mb% | %filesize_b%\n\n%fps% %bitrate%\n"
                                   "%videotech%/%audiotech%/%subtitles% %unknown% 100%\n\n")
    assert header_lines(video, INFO, profile) == [f"{Path('/videos')} | 0.10 GB | 100 MB | 104 857 600 bytes", "", "25 fps 4.00 Mb/s",
                                                  "h264/aac/no %unknown% 100%"]
    profile.set("thousands_with_spaces", False)  # D-025: Separate thousands by spaces, on by default
    assert header_lines(video, INFO, profile)[0] == f"{Path('/videos')} | 0.10 GB | 100 MB | 104857600 bytes"
    profile.set("header_template", " \n")
    assert header_lines(video, INFO, profile) == []


def test_the_header_takes_the_height_of_its_lines_and_none_without_text(qtbot: QtBot) -> None:
    # D-020: an empty header text means no header, so the thumbnails take its room
    profile = fast_profile()
    assert header_height(["one", "", "three"], profile) == 3 * QFontMetrics(header_font(profile)).lineSpacing() + profile.whole("margin")
    assert header_height([], profile) == 0


def test_the_time_text_keeps_its_size_until_it_would_be_too_wide(qtbot: QtBot) -> None:
    # decision D-004
    profile = Profile("x")
    wide = time_font(profile, 1000, "00:20:00")
    assert wide is not None and wide.pixelSize() == 14
    narrow = time_font(profile, 60, "00:20:00")
    assert narrow is not None and narrow.pixelSize() < 14
    assert QFontMetrics(narrow).horizontalAdvance("00:20:00") <= 30
    assert time_font(profile, 1, "00:20:00") is None


def test_the_sheet_is_drawn_at_its_content_size_on_its_background(qtbot: QtBot) -> None:
    rules = AutoGridRules(400, 300, 5, 0, 5, 5, 60, 4, 1, 1)
    grid = Grid(2, 2, 20, 10)
    frame = Frame(1.0, 20, 10, bytes([255, 0, 0]) * 200)
    profile = Profile("x")
    profile.set("time_on", False)
    image = draw_sheet(SheetLayout(grid, rules, []), [frame] * 3, profile)
    assert (image.width(), image.height()) == sheet_size(grid, rules) == (55, 35)
    assert image.pixelColor(10, 10) == QColor(255, 0, 0)  # a thumbnail
    assert image.pixelColor(2, 2) == QColor(0, 0, 0)  # the margin
    assert image.pixelColor(40, 25) == QColor(0, 0, 0)  # the fourth place has no frame


def test_clock_shows_hours_minutes_and_seconds() -> None:
    assert [clock(seconds) for seconds in (0, 59.9, 61, 3725, -3)] == ["00:00:00", "00:00:59", "00:01:01", "01:02:05", "00:00:00"]


def test_a_sheet_of_a_real_video_is_made_and_saved(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    folder = tmp_path / "videos"
    folder.mkdir()
    video = folder / "clip.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    result = make_sheet(video, fast_profile(), ProgramSettings(), threading.Event())
    assert (result.output, result.skipped) == (folder / "clip.mp4.jpg", False)
    assert not QImage(str(result.output)).isNull()
    assert sorted(path.name for path in folder.iterdir()) == ["clip.mp4", "clip.mp4.jpg"]  # no temporary file is left behind
    assert not make_sheet(video, fast_profile(), ProgramSettings(), threading.Event()).skipped  # D-015: Skip ... already EXIST is off by default
    skipping = ProgramSettings()
    skipping.set("skip_existing", True)
    assert make_sheet(video, fast_profile(), skipping, threading.Event()).skipped


def test_a_rotated_video_gives_an_upright_sheet(qtbot: QtBot, test_videos: VideoSamples) -> None:
    # decision D-005: a quarter turn makes the thumbnails tall
    sheet = make_sheet_image(test_videos.rotated[90], fast_profile(), threading.Event())
    assert sheet.layout.grid.thumbnail_height > sheet.layout.grid.thumbnail_width


def test_the_output_is_named_after_the_video() -> None:
    profile = ProgramSettings()  # D-017: the name and format come from the Environment window
    assert output_path(Path("/v/clip.mp4"), profile) == Path("/v/clip.mp4.jpg")  # D-015: the extension stays, so clip.mkv never collides
    profile.set("remove_video_extension", True)
    assert output_path(Path("/v/clip.final.mp4"), profile) == Path("/v/clip.final.jpg")
    profile.set("output_format", "png")
    assert output_path(Path("/v/clip.mp4"), profile) == Path("/v/clip.png")


@pytest.mark.parametrize(("key", "value"), [("own_folder_on", True), ("one_level_up", True), ("one_level_up_folder_on", True),
                                            ("naming", "folder_name")])
def test_choices_of_a_later_version_are_named(key: str, value: str | bool) -> None:
    profile = Profile("x")
    program = ProgramSettings()
    assert not_yet_working(profile, program) == []
    (program if key in program.values else profile).set(key, value)  # D-017: the output folder choices are in Settings
    assert len(not_yet_working(profile, program)) == 1


def simple_profile() -> Profile:
    profile = fast_profile()
    for key, value in (("grid_mode", "simple"), ("simple_columns", 3), ("simple_rows", 2), ("simple_tile_width", 32)):
        profile.set(key, value)
    return profile


def test_the_simple_matrix_makes_its_sheet(qtbot: QtBot, test_videos: VideoSamples) -> None:
    # D-022: X by Y tiles of the Tile Width, the height from the video's shape, the sheet trimmed (D-006)
    profile = simple_profile()
    assert not_yet_working(profile, ProgramSettings()) == []
    sheet = make_sheet_image(test_videos.plain, profile, threading.Event())
    assert sheet.layout.grid == Grid(3, 2, 32, 18)  # 64 x 36: 32 * 36 / 64 = 18
    assert (sheet.image.width(), sheet.image.height()) == sheet_size(sheet.layout.grid, sheet.layout.rules)
    upright = make_sheet_image(test_videos.rotated[90], profile, threading.Event())
    assert upright.layout.grid == Grid(3, 2, 18, 32)  # D-022: a vertical video swaps the Tile Width to the height by default


def test_a_simple_sheet_too_large_fails_before_any_frame(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    # owner rule OR-4: X Tiles of a million is the person's choice (D-007), but fails that video with a message, at once
    taken: list[float] = []

    def counted(*arguments: object) -> Frame:
        taken.append(0.0)
        raise AssertionError("no frame should be taken")

    monkeypatch.setattr(sheetjob, "grab_frame", counted)
    profile = simple_profile()
    profile.set("simple_columns", 1000000)
    profile.set("simple_rows", 1000000)
    with pytest.raises(GridError):
        make_sheet_image(test_videos.plain, profile, threading.Event())
    assert taken == []


def test_a_long_video_name_still_gets_its_sheet(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    video = tmp_path / ("v" * 240 + ".mp4")
    video.write_bytes(test_videos.plain.read_bytes())
    assert make_sheet(video, fast_profile(), ProgramSettings(), threading.Event()).output == tmp_path / ("v" * 240 + ".mp4.jpg")


def test_a_sheet_too_large_to_make_gives_an_error(qtbot: QtBot) -> None:
    with pytest.raises(GridError):
        draw_sheet(SheetLayout(Grid(1, 1, 1000000, 1000000), AutoGridRules(1000000, 1000000, 0, 0, 0, 0, 60, 1, 1, 1), []), [], Profile("x"))


@pytest.mark.parametrize(("on", "unit", "expected"), [(False, "seconds", Cut(0.0, CutUnit.SECONDS)), (True, "seconds", Cut(1.0, CutUnit.SECONDS)),
                                                     (True, "percent", Cut(10.0, CutUnit.PERCENT))])
def test_cut_first_cuts_the_chosen_value_only_when_on(on: bool, unit: str, expected: Cut) -> None:
    # D-015: Cut first keeps both a % and a sec value, as in the reference program
    profile = Profile("x")
    profile.set("cut_start_on", on)
    profile.set("cut_start_unit", unit)
    assert sheetjob._cut(profile, "cut_start") == expected


def test_the_contour_is_drawn_only_when_on(qtbot: QtBot) -> None:
    profile = Profile("x")
    profile.set("time_colour", "#ffffff")
    profile.set("time_contour_colour", "#ff0000")
    profile.set("time_contour", "contour_3")
    layout = SheetLayout(Grid(1, 1, 200, 100), AutoGridRules(400, 300, 5, 0, 5, 5, 60, 1, 1, 1), [])
    frames = [Frame(61.0, 200, 100, bytes([0, 0, 255]) * 20000)]  # blue, so only the contour is red

    def red_pixels() -> int:
        image = draw_sheet(layout, frames, profile)
        return sum(1 for x in range(image.width()) for y in range(image.height()) if image.pixelColor(x, y).red() > 200 > image.pixelColor(x, y).green())

    assert red_pixels() > 0
    profile.set("time_contour_on", False)
    assert red_pixels() == 0
