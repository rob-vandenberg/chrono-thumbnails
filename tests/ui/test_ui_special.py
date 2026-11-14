import threading
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QLabel, QPlainTextEdit, QSpinBox
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.profile import Profile, save_profile
from chrono_thumbnails.config.settings import ProgramSettings, Settings
from chrono_thumbnails.core.autogrid import AutoGridRules, Grid, GridError, sheet_size
from chrono_thumbnails.core.specialgrid import PRESETS, SpecialLayout, Tile, layout_picture
from chrono_thumbnails.engine import grab
from chrono_thumbnails.engine.grab import Frame
from chrono_thumbnails.ui import sheetjob
from chrono_thumbnails.ui.profileeditor import ProfileEditor
from chrono_thumbnails.ui.sheet import SheetLayout, draw_sheet
from chrono_thumbnails.ui.sheetjob import make_sheet, make_sheet_image, not_yet_working
from tests.conftest import VideoSamples
from tests.ui.test_ui_sheet import fast_profile

# --- Version ------------------------------------------------------------
__version__ = "test_ui_special.py 0.0.64"

# --- Version history ----------------------------------------------------
# v0.0.64: The stand-ins for reading and grabbing take the Cancel argument of 0.0.63
# v0.0.59: The tiles are checked without the Tile outlines, which now take effect (D-025)
# v0.0.58: The frames are taken in time order and fill the tiles column by column, the default Timeline Flow (D-024)
# v0.0.57: Initial: the Special matrix through the work for one video, its drawing and its window (D-023)


def special_profile(**values: int | str) -> Profile:
    profile = fast_profile()
    profile.set("grid_mode", "special")
    for key, value in values.items():
        profile.set(key, value)
    return profile


def test_a_preset_makes_its_sheet_with_each_frame_at_its_tile_size(qtbot: QtBot, test_videos: VideoSamples,
                                                                   monkeypatch: pytest.MonkeyPatch) -> None:
    # D-023: the Special matrix takes effect; every frame is grabbed at the size of its own tile
    sizes: list[tuple[int, int]] = []

    def recording(video: Path, stream: int, position: float, width: int, height: int, odd: float | None,
                  cancelled: object = None) -> Frame:
        sizes.append((width, height))
        return grab.grab_frame(video, stream, position, width, height, odd)

    monkeypatch.setattr(sheetjob, "grab_frame", recording)
    profile = special_profile(special_preset=3)
    assert not_yet_working(profile, ProgramSettings()) == []
    sheet = make_sheet_image(test_videos.plain, profile, threading.Event())
    assert sheet.layout.special == PRESETS[2]
    grid = sheet.layout.grid
    assert (grid.columns, grid.rows) == (4, 4)
    assert (sheet.image.width(), sheet.image.height()) == sheet_size(grid, sheet.layout.rules)  # D-006: trimmed
    assert sheet.image.width() <= 400 and sheet.image.height() <= 300  # within the largest sheet of fast_profile
    large = (2 * grid.thumbnail_width + 5, 2 * grid.thumbnail_height + 5)
    small = (grid.thumbnail_width, grid.thumbnail_height)
    # D-024 (1.0.75): the Timeline Flow starts at Row by Row, so the frames fill the places from left to right, then down
    assert sizes == [large] * 2 + [small] * 8  # the two large tiles of this preset stand in the first row


def test_the_construction_set_and_a_slot_are_used_instead_of_a_preset(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-023: an own set, saved as a real sheet next to the video
    video = tmp_path / "clip.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    profile = special_profile(special_use="construction_set", special_layout="AA#\nAA#")
    result = make_sheet(video, profile, ProgramSettings(), threading.Event())
    assert not QImage(str(result.output)).isNull()
    sheet = make_sheet_image(video, profile, threading.Event())
    assert sheet.layout.special == SpecialLayout(3, 2, (Tile(0, 0, 2, 2), Tile(2, 0, 1, 1), Tile(2, 1, 1, 1)))
    profile = special_profile(special_use="slot_2", special_slot_2="#/#")
    assert make_sheet_image(video, profile, threading.Event()).layout.special == SpecialLayout(1, 2, (Tile(0, 0, 1, 1), Tile(0, 1, 1, 1)))


@pytest.mark.parametrize(("values", "message"), [
    ({"special_use": "construction_set"}, "Construction Set: the layout has no tiles"),
    ({"special_use": "slot_1", "special_slot_1": "AA/A#"}, "Slot 1: the cells of \"A\""),
    ({"special_preset": 31}, "there is no preset 31"),
    ({"special_preset": 0}, "there is no preset 0"),
])
def test_a_bad_layout_fails_that_video_with_a_message(qtbot: QtBot, test_videos: VideoSamples, values: dict[str, int | str],
                                                     message: str) -> None:
    # OR-4: the video fails alone with a clear message, before any frame is taken
    with pytest.raises(GridError, match=message):
        make_sheet_image(test_videos.plain, special_profile(**values), threading.Event())


def test_tiles_of_different_sizes_are_drawn_each_in_its_place(qtbot: QtBot) -> None:
    rules = AutoGridRules(sheet_max_width=1000, sheet_max_height=1000, margin=2, header_height=0, gap_width=1, gap_height=1,
                          max_seconds_between_frames=60, fewest_rows_square=3, most_rows_square=9)
    layout = SheetLayout(Grid(3, 2, 10, 10), rules, [], SpecialLayout(3, 2, (Tile(0, 0, 2, 2), Tile(2, 0, 1, 1), Tile(2, 1, 1, 1))))
    frames = [Frame(1.0, 21, 21, bytes([255, 0, 0]) * 441), Frame(2.0, 10, 10, bytes([0, 255, 0]) * 100),
              Frame(3.0, 10, 10, bytes([0, 0, 255]) * 100)]
    profile = Profile("x")
    profile.set("time_on", False)
    profile.set("outline_on", False)  # D-025: the outline, on by default, would cover the tiles' edge pixels
    image = draw_sheet(layout, frames, profile)
    assert (image.width(), image.height()) == (36, 25)  # 2*2 + 3*10 + 2*1; 2*2 + 2*10 + 1
    assert image.pixelColor(2, 2) == QColor(255, 0, 0) and image.pixelColor(22, 22) == QColor(255, 0, 0)  # the large tile
    assert image.pixelColor(24, 2) == QColor(0, 255, 0) and image.pixelColor(33, 22) == QColor(0, 0, 255)
    assert image.pixelColor(23, 2) == QColor(0, 0, 0)  # the gap stays background


def test_the_special_matrix_window_shows_the_preset_and_the_own_sets(qtbot: QtBot) -> None:
    # D-023: the preset's number with its picture, a box of several lines for the Construction Set and each slot
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    preset = editor.editors["special_preset"].widget
    spin = preset.findChildren(QSpinBox)[0]
    picture = preset.findChildren(QLabel)[0]
    assert picture.text() == layout_picture(PRESETS[0])
    spin.setValue(29)
    assert picture.text() == layout_picture(PRESETS[28]) and editor.current("special_preset") == 29
    spin.setValue(99)
    assert picture.text() == "No preset 99"
    for key in ("special_layout", "special_slot_1", "special_slot_2", "special_slot_3"):
        box = editor.editors[key].widget
        assert isinstance(box, QPlainTextEdit) and box.isEnabled()
    box = editor.editors["special_layout"].widget
    assert isinstance(box, QPlainTextEdit)
    box.setPlainText("AA#\nAA#")
    assert editor.current("special_layout") == "AA#\nAA#"
    assert editor.save()  # saved, so closing the editor asks nothing
