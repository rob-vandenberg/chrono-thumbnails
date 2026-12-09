import re
import threading
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage, QImageReader
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import BY_KEY
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.core.autogrid import AutoGridRules, Grid
from chrono_thumbnails.core.videoinfo import VideoInfo, parse_ffprobe_json
from chrono_thumbnails.engine.grab import Frame
from chrono_thumbnails.ui import sheeteffects, sheetjob
from chrono_thumbnails.ui.sheet import SheetLayout, draw_sheet
from chrono_thumbnails.ui.sheeteffects import effects_of
from chrono_thumbnails.engine.sheetrules import fitted_size
from chrono_thumbnails.ui.sheetjob import make_sheet_image
from tests.conftest import VideoSamples

# --- Version ------------------------------------------------------------
__version__ = "test_ui_effects.py 3.0.133"

# --- Version history ----------------------------------------------------
# v3.0.133: Tests run in Dutch too: a bad picture is known by its path; a test of the US English words is marked english_words (D-034)
# v3.0.132: fitted_size comes from engine/sheetrules.py (D-034)
# v2.0.100: The keys of the merged choices; a message names the field by its new name (D-029)
# v0.0.70: Cut Corners cuts a corner off straight (D-025)
# v0.0.67: Force 16:9 with bars, the white border around the frame, the Outside border as a line (D-022, D-025)
# v0.0.64: The stand-ins for reading and grabbing take the Cancel argument of 0.0.63
# v0.0.60: A large background picture is read
# v0.0.59: Initial: the tile effects, the outside border, the own background, the watermark and Use it for 16:9 (D-025)

# One blue tile of 40 x 20 at (5, 5) on a black sheet of 50 x 30: margin 5, no header, no time text.
LAYOUT = SheetLayout(Grid(1, 1, 40, 20), AutoGridRules(400, 300, 5, 0, 5, 5, 60, 1, 1, 1), [])
BLUE = (0, 0, 255)
FRAMES = [Frame(1.0, 40, 20, bytes(BLUE) * 800)]
EFFECT_KEYS = ("white_border_on", "greyscale", "outside_border_on", "cut_corners", "outline_on", "shadow_on", "background_image_on",
               "watermark_on", "zoom_small_pictures", "bars_in")


def plain_profile(**values: int | str | bool) -> Profile:
    """Every effect off, no time text."""
    profile = Profile("x")
    for key, value in {"time_on": False, "outline_on": False, **values}.items():
        profile.set(key, value)
    return profile


def rgb(image: QImage, x: int, y: int) -> tuple[int, int, int]:
    colour = image.pixelColor(x, y)
    return colour.red(), colour.green(), colour.blue()


def picture(path: Path, width: int, height: int, colour: str, centre: str | None = None) -> Path:
    """A PNG of one colour, with a centre of another colour of half its size."""
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor(colour))
    if centre is not None:
        for x in range(width // 4, width // 4 + width // 2):
            for y in range(height // 4, height // 4 + height // 2):
                image.setPixelColor(x, y, QColor(centre))
    assert image.save(str(path))
    return path


def test_every_effect_takes_effect_now() -> None:
    # D-025: none of them is greyed out as a later option any more
    for key in (*EFFECT_KEYS, "white_border_px", "outside_border_colour", "cut_corners_template", "outline_colour", "outline_px", "shadow_colour",
                "shadow_contour", "shadow_opacity", "shadow_offset", "background_image", "watermark_image", "watermark_transparent_colour",
                "watermark_opacity", "watermark_position", "thousands_with_spaces"):
        assert BY_KEY[key].takes_effect, key


def test_with_every_effect_off_the_sheet_is_the_tile_on_its_background(qtbot: QtBot) -> None:
    # D-025 item 1: with the options off a sheet is drawn as before
    image = draw_sheet(LAYOUT, FRAMES, plain_profile())
    assert (rgb(image, 0, 0), rgb(image, 4, 4), rgb(image, 5, 5), rgb(image, 44, 24), rgb(image, 45, 25)) == ((0, 0, 0), (0, 0, 0), BLUE, BLUE, (0, 0, 0))


def test_the_outline_and_the_white_border_lie_inside_the_tile(qtbot: QtBot) -> None:
    # D-025 item 2: the outline at the tile's very edge, the white border just inside it
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(outline_on=True, outline_colour="#ff0000", outline_px=2))
    assert [rgb(image, x, 15) for x in (4, 5, 6, 7)] == [(0, 0, 0), (255, 0, 0), (255, 0, 0), BLUE]
    assert [rgb(image, 25, y) for y in (24, 23, 22, 25)] == [(255, 0, 0), (255, 0, 0), BLUE, (0, 0, 0)]
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(outline_on=True, outline_colour="#ff0000", white_border_on=True, white_border_px=3))
    assert [rgb(image, x, 15) for x in (5, 6, 8, 9)] == [(255, 0, 0), (255, 255, 255), (255, 255, 255), BLUE]


def test_the_drop_shadow_lies_behind_the_tile_at_its_offset_and_opacity(qtbot: QtBot) -> None:
    # D-025 item 2: moved to the bottom right, or with Shadow contour around the whole tile
    shadow = {"shadow_on": True, "shadow_colour": "#ff0000", "shadow_offset": 3}
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(**shadow))
    assert (rgb(image, 46, 26), rgb(image, 44, 24), rgb(image, 3, 3), rgb(image, 46, 6)) == ((255, 0, 0), BLUE, (0, 0, 0), (0, 0, 0))
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(**shadow, shadow_contour=True))
    assert (rgb(image, 3, 3), rgb(image, 46, 26), rgb(image, 1, 1)) == ((255, 0, 0), (255, 0, 0), (0, 0, 0))
    half = rgb(draw_sheet(LAYOUT, FRAMES, plain_profile(**shadow, shadow_opacity=50)), 46, 26)
    assert 120 <= half[0] <= 135 and half[1:] == (0, 0)


def test_gray_scale_tiles_make_the_frames_grey(qtbot: QtBot) -> None:
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(greyscale=True))
    red, green, blue = rgb(image, 25, 15)
    assert red == green == blue and red > 0


def test_the_outside_border_is_a_line_of_one_pixel_at_the_edge(qtbot: QtBot) -> None:
    # D-025 (0.0.67): the reference program draws the perimeter of the sheet, not the whole margin
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(outside_border_on=True, outside_border_colour="#00ff00"))
    assert (rgb(image, 0, 0), rgb(image, 0, 15), rgb(image, 49, 29), rgb(image, 25, 0)) == ((0, 255, 0),) * 4
    assert (rgb(image, 1, 1), rgb(image, 4, 15)) == ((0, 0, 0), (0, 0, 0))  # inside the line the margin is background again


def test_cut_corners_cuts_a_corner_off_straight(qtbot: QtBot) -> None:
    # D-025 (0.0.70): a dog-ear, a fifth of the tile's height, in the corners of the template
    top_left = draw_sheet(LAYOUT, FRAMES, plain_profile(cut_corners=True, cut_corners_template="top_left"))
    assert rgb(top_left, 6, 6) == (0, 0, 0)  # the top left corner of the first tile is cut away
    assert rgb(top_left, 44, 6) == BLUE and rgb(top_left, 25, 15) == BLUE  # the other corners and the middle stay
    bottom_right = draw_sheet(LAYOUT, FRAMES, plain_profile(cut_corners=True, cut_corners_template="bottom_right"))
    assert rgb(bottom_right, 6, 6) == BLUE and rgb(bottom_right, 44, 24) == (0, 0, 0)
    both = draw_sheet(LAYOUT, FRAMES, plain_profile(cut_corners=True, cut_corners_template="tl_br"))
    assert rgb(both, 6, 6) == (0, 0, 0) and rgb(both, 44, 24) == (0, 0, 0)


def test_your_background_covers_the_sheet_and_a_small_one_needs_zoom(qtbot: QtBot, tmp_path: Path) -> None:
    # D-025 item 3: a larger picture is scaled down to cover the sheet; a smaller one keeps its size unless Zoom-in is on
    large = picture(tmp_path / "large.png", 200, 120, "#00ff00")
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(background_image_on=True, background_image=str(large)))
    assert (rgb(image, 0, 0), rgb(image, 49, 29), rgb(image, 25, 15)) == ((0, 255, 0), (0, 255, 0), BLUE)
    small = picture(tmp_path / "small.png", 10, 6, "#00ff00")
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(background_image_on=True, background_image=str(small)))
    assert rgb(image, 0, 0) == (0, 0, 0)
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(background_image_on=True, background_image=str(small), zoom_small_pictures=True))
    assert rgb(image, 0, 0) == (0, 255, 0)


def test_the_watermark_lies_over_the_sheet_without_its_transparency_colour(qtbot: QtBot, tmp_path: Path) -> None:
    # D-025 item 4: a 12 x 8 picture, white with a red centre, in the bottom right corner inside the margin: x 33-44, y 17-24
    mark = picture(tmp_path / "mark.png", 12, 8, "#ffffff", "#ff0000")
    values: dict[str, int | str | bool] = {"watermark_on": True, "watermark_image": str(mark), "watermark_opacity": 100}
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(**values))
    assert (rgb(image, 39, 21), rgb(image, 34, 18), rgb(image, 20, 10)) == ((255, 0, 0), BLUE, BLUE)
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(**{**values, "watermark_opacity": 50}))
    red, green, blue = rgb(image, 39, 21)
    assert 120 <= red <= 135 and green == 0 and 120 <= blue <= 135
    image = draw_sheet(LAYOUT, FRAMES, plain_profile(**values, watermark_position="top_left", zoom_small_pictures=True))
    assert (rgb(image, 20, 15), rgb(image, 6, 6)) == ((255, 0, 0), BLUE)  # 30 x 20 from (5, 5): the red centre 15 x 10 from (12.5, 10)


@pytest.mark.parametrize(("values", "message"), [
    ({"background_image_on": True}, "Your background: no picture is chosen"),
    ({"background_image_on": True, "background_image": "/no/such/picture.png"}, "Your background: the picture /no/such/picture.png"),
    ({"watermark_on": True, "watermark_image": "NOT_A_PICTURE"}, "Watermark: the picture"),
    ({"watermark_on": False, "watermark_opacity": 101, "shadow_on": True, "shadow_opacity": -1}, "Shadow opacity must be from 0 to 100"),
    ({"white_border_on": True, "white_border_px": -1}, "White border width must be 0 or more"),
    ({"outline_on": True, "outline_px": -2}, "Outline width must be 0 or more"),
])
@pytest.mark.english_words
def test_a_bad_value_or_picture_gives_a_message(qtbot: QtBot, tmp_path: Path, values: dict[str, int | str | bool], message: str) -> None:
    # OR-4: a value of an option that is off is not checked; one that is on fails with a message naming it
    if values.get("watermark_image") == "NOT_A_PICTURE":
        values = {**values, "watermark_image": str(tmp_path / "notes.png")}
        (tmp_path / "notes.png").write_text("not a picture")
    with pytest.raises(ValueError, match="^" + re.escape(message)):
        effects_of(plain_profile(**values))


def test_a_bad_picture_fails_the_video_before_any_frame(qtbot: QtBot, test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    # OR-4: the picture is read before the first frame is taken
    grabs: list[float] = []

    def counted(video: Path, stream: int, position: float, width: int, height: int, odd: float | None,
                  cancelled: object = None) -> Frame:
        grabs.append(position)
        return Frame(position, width, height, bytes(width * height * 3))

    monkeypatch.setattr(sheetjob, "grab_frame", counted)
    with pytest.raises(ValueError, match="/no/such.png"):  # the message names the picture, in every language (D-034)
        make_sheet_image(test_videos.plain, plain_profile(background_image_on=True, background_image="/no/such.png"), threading.Event())
    assert grabs == []


FOUR_THREE: VideoInfo = parse_ffprobe_json('{"streams": [{"index": 0, "codec_type": "video", "codec_name": "h264", "width": 640, "height": 480, '
                                           '"avg_frame_rate": "25/1"}], "format": {"duration": "60"}}')


def test_the_largest_size_of_the_video_shape_fits_inside_the_tile() -> None:
    assert (fitted_size(640, 480, 160, 90), fitted_size(1920, 1080, 160, 90), fitted_size(1, 1000, 160, 90)) == ((120, 90), (160, 90), (1, 90))


@pytest.mark.parametrize(("own_colour", "grabbed", "left_edge"), [(False, (120, 90), (0, 0, 0)), (True, (120, 90), (0, 0, 255))])
def test_force_16_9_puts_bars_around_the_frame(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, own_colour: bool,
                                                grabbed: tuple[int, int], left_edge: tuple[int, int, int]) -> None:
    # D-022, D-025 (0.0.67): the reference program never stretches the frame: it keeps its shape and fills the rest with black
    # bars, or with the background colour when Use it for 16:9 is on
    grabs: list[tuple[int, int]] = []

    def fake(video: Path, stream: int, position: float, width: int, height: int, odd: float | None,
                  cancelled: object = None) -> Frame:
        grabs.append((width, height))
        return Frame(position, width, height, bytes([255, 0, 0]) * (width * height))

    def probe(video: Path, cancelled: object = None) -> VideoInfo:
        return FOUR_THREE

    monkeypatch.setattr(sheetjob, "probe_video", probe)
    monkeypatch.setattr(sheetjob, "grab_frame", fake)
    profile = plain_profile(grid_mode="simple", simple_columns=1, simple_rows=1, simple_tile_width=160, tile_height="force_16_9",
                            header_template="", bars_in="background" if own_colour else "black", background_colour="#0000ff")
    image = make_sheet_image(Path("/v/clip.mp4"), profile, threading.Event()).image
    assert grabs == [grabbed]
    margin = profile.whole("margin")
    assert (image.width(), image.height()) == (160 + 2 * margin, 90 + 2 * margin)
    assert (rgb(image, margin, margin + 45), rgb(image, margin + 80, margin + 45)) == (left_edge, (255, 0, 0))


def test_the_white_border_lies_around_the_frame(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-025 (0.0.67): the reference program draws the border around the tile's frame, so the frame is that much smaller
    grabs: list[tuple[int, int]] = []

    def fake(video: Path, stream: int, position: float, width: int, height: int, odd: float | None,
             cancelled: object = None) -> Frame:
        grabs.append((width, height))
        return Frame(position, width, height, bytes([255, 0, 0]) * (width * height))

    def probe(video: Path, cancelled: object = None) -> VideoInfo:
        return FOUR_THREE

    monkeypatch.setattr(sheetjob, "probe_video", probe)
    monkeypatch.setattr(sheetjob, "grab_frame", fake)
    profile = plain_profile(grid_mode="simple", simple_columns=1, simple_rows=1, simple_tile_width=160, header_template="",
                            white_border_on=True, white_border_px=4, outline_on=False)
    image = make_sheet_image(Path("/v/clip.mp4"), profile, threading.Event()).image
    assert grabs == [(152, 112)]  # the tile is 160 x 120 for this 4:3 video: 4 pixels of border on every side
    margin = profile.whole("margin")
    assert rgb(image, margin + 2, margin + 60) == (255, 255, 255)  # the band around the frame
    assert rgb(image, margin + 80, margin + 60) == (255, 0, 0)  # the frame itself


def test_a_large_background_picture_is_read(qtbot: QtBot, tmp_path: Path) -> None:
    # OR-2 (0.0.60): Qt's reader refuses pictures over a memory limit (256 MB by default); a large panorama must still be read
    picture = tmp_path / "large.png"
    image = QImage(800, 600, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    assert image.save(str(picture))
    earlier = QImageReader.allocationLimit()
    QImageReader.setAllocationLimit(1)  # 1 MB: the 800 x 600 picture (1.9 MB decoded) stands for one over the real limit
    try:
        profile = Profile("x")
        profile.set("background_image_on", True)
        profile.set("background_image", str(picture))
        assert sheeteffects._picture(profile, "background_image_on", "background_image").width() == 800
    finally:
        QImageReader.setAllocationLimit(earlier)
